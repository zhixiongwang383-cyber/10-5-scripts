"""Append this run's real Sorftime directions without resaving the workbook.

Default invocation creates a preview only. Pass --commit to append explicitly
authorized new records. All workbook ZIP parts except the direction worksheet
remain byte-for-byte identical after decompression; historical XML rows remain
byte-for-byte identical. Never use this script for another run without checking
its input and output directory first.
"""

import argparse
import collections
import contextlib
import datetime as dt
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

import openpyxl
from openpyxl.styles.numbers import is_date_format
from openpyxl.utils.datetime import to_excel

sys.stdout.reconfigure(encoding='utf-8')
RUN = Path(__file__).resolve().parent
DEFAULT_DB = Path(r'E:\10.5-脚本\shared-direction-database-us-working.xlsx')
LOCAL = dt.timezone(dt.timedelta(hours=8))
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
PAUSED = '新品销售占比、P1价格、P1同形态产品数、评分竞争、搜索趋势=not_run；本轮硬条件为月搜索量>3000及前三页新品数占比>12%'
ROW_RX = re.compile(rb'<row\b[^>]*(?:/>|>.*?</row>)', re.S)


def normalized(value):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', str(value or '')).lower()).strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


def first(record, *keys, default=None):
    for key in keys:
        value = record.get(key)
        if value is not None and value != '':
            return value
    return default


def timestamp(value):
    if isinstance(value, (int, float)):
        # Unix seconds or milliseconds; preserve actual source resolution.
        value = dt.datetime.fromtimestamp(value / (1000 if value > 1e11 else 1), LOCAL)
    if isinstance(value, dt.datetime):
        parsed = value
    elif isinstance(value, str):
        value = value.strip().replace('Z', '+00:00')
        parsed = dt.datetime.fromisoformat(value)
    else:
        raise ValueError('缺少可解析的真实调用时间')
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=LOCAL)
    return parsed.astimezone(LOCAL)


def clean_text(value):
    if value is None:
        return ''
    value = str(value)
    if len(value) > 32767:
        raise ValueError('单元格文本超过Excel限制')
    if re.search(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', value):
        raise ValueError('文本包含不合法XML控制字符')
    return value


def workbook_state(data):
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False)
    if '共享查重数据库' not in wb.sheetnames or '产品库_ASIN模板' not in wb.sheetnames:
        raise ValueError('必需工作表缺失')
    sheet = wb['共享查重数据库']
    all_rows = list(sheet.iter_rows(values_only=False))
    headers = [c.value for c in all_rows[5][:11]]
    expected = ['序号', '标准方向键', '方向原词', '中文翻译', '首次查询日期', '最近查询日期',
                '来源脚本', '最近结果', '复查状态', '淘汰/结论摘要', '备注']
    if headers != expected:
        raise ValueError(f'工作库真实表头不符合导入结构：{headers}')
    records = []
    by_key, by_term = {}, {}
    max_serial = 0
    last_data_row = 6
    status_styles = {}
    for rn, row in enumerate(all_rows[6:], 7):
        values = [c.value for c in row[:11]]
        if not values[1] and not values[2]:
            continue
        key = normalized(values[1])
        if key in by_key:
            raise ValueError(f'现有B键重复：{key}')
        rec = {'row': rn, 'serial': values[0], 'key': values[1], 'keyword': values[2],
               'status': values[8], 'values': values}
        records.append(rec)
        by_key[key] = rec
        for term in (key, normalized(values[2]), key.split('|', 1)[0].strip()):
            if term:
                by_term.setdefault(term, rec)
        if isinstance(values[0], int):
            max_serial = max(max_serial, values[0])
        if values[8]:
            status_styles[str(values[8])] = row[8]._style_id
        last_data_row = rn
    template = all_rows[last_data_row - 1]
    styles = [c._style_id for c in template[:11]]
    for ci in (4, 5):
        if not is_date_format(template[ci].number_format):
            raise ValueError('模板日期列没有日期样式，不能安全复制')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        workbook = ET.fromstring(z.read('xl/workbook.xml'))
        rid = next(s for s in workbook.find('s:sheets', NS) if s.attrib['name'] == '共享查重数据库').attrib['{' + NS['r'] + '}id']
        rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        target = next(r.attrib['Target'] for r in rels if r.attrib['Id'] == rid)
        sheet_path = target.lstrip('/') if target.startswith('/') else 'xl/' + target
        sheet_path = sheet_path.replace('xl/xl/', 'xl/')
        xml = z.read(sheet_path)
    existing_xml_rows = ROW_RX.findall(xml)
    # Reserve even styled or empty rows, instead of overwriting any old XML row.
    last_xml_row = max(int(re.search(rb'\br="(\d+)"', row).group(1)) for row in existing_xml_rows)
    state = {'sheet_names': wb.sheetnames, 'records': records, 'by_key': by_key,
             'by_term': by_term, 'max_serial': max_serial, 'last_row': max(last_xml_row, last_data_row),
             'styles': styles, 'status_styles': status_styles, 'sheet_path': sheet_path,
             'xml': xml, 'xml_rows': existing_xml_rows, 'epoch': wb.epoch}
    wb.close()
    return state


def classify(rec):
    # A source rejection must never become a pending review merely because a
    # caller supplied database_status=待复核 or a new status name was introduced.
    state = str(first(rec, 'admission_status', 'status', default='')).upper()
    if any(x in state for x in ('NOT_ELIGIBLE', 'NOT_QUALIFIED', 'FAIL', 'EXCLUDED', 'REJECT', '禁用', '不通过', '淘汰', '避雷')):
        return '避雷'
    explicit = rec.get('database_status')
    if explicit in {'待复核', '避雷'}:
        return explicit
    return '待复核'


def make_preview(records, state, now, history_terms):
    previews, chosen, skipped, invalid = [], [], [], []
    grouped = collections.OrderedDict()
    for number, original in enumerate(records, 1):
        rec = dict(original)
        rec['_input_ids'] = rec.get('candidate_ids', [first(rec, 'candidate_id', 'id', default=number)])
        key = normalized(first(rec, 'direction_key', 'standard_key', '标准方向键'))
        keyword = clean_text(first(rec, 'keyword', 'core_keyword', '方向原词', default=''))
        rec['_key'], rec['_keyword'] = key, keyword
        try:
            if not key or not keyword:
                raise ValueError('缺少标准方向键或方向原词')
            rec['_call_time'] = timestamp(first(rec, 'query_time', 'call_time', 'called_at', 'source_timestamp', '调用时间', 'query_date'))
            if rec['_call_time'] < now - dt.timedelta(hours=24) or rec['_call_time'] > now + dt.timedelta(minutes=10):
                raise ValueError('真实调用时间不在当前滚动24小时内')
            rec['_source'] = clean_text(first(rec, 'source_skill', 'source', '来源技能/脚本', default=''))
            rec['_reason'] = clean_text(first(rec, 'reason', 'conclusion', 'latest_result', '最近结果', default=''))
            if not rec['_source'] or not rec['_reason']:
                raise ValueError('缺少来源技能或支持结论')
        except Exception as exc:
            invalid.append({'candidate_ids': rec['_input_ids'], 'keyword': keyword, 'reason': str(exc)})
            previews.append({'候选编号': rec['_input_ids'], '导入动作': '不可导入', '标准方向键': key,
                             '方向原词': keyword, '导入摘要': str(exc)})
            continue
        if key in grouped:
            previous = grouped[key]
            aliases = list(dict.fromkeys(previous.get('aliases', []) + [previous['_keyword']] + rec.get('aliases', []) + [keyword]))
            ids = previous['_input_ids'] + rec['_input_ids']
            earliest = min(previous.get('_first_call_time', previous['_call_time']), rec['_call_time'])
            keep = rec if rec['_call_time'] >= previous['_call_time'] else previous
            keep['aliases'], keep['_input_ids'], keep['_first_call_time'] = aliases, ids, earliest
            grouped[key] = keep
        else:
            rec['_first_call_time'] = rec['_call_time']
            grouped[key] = rec
    for key, rec in grouped.items():
        keyword = rec['_keyword']
        aliases = rec.get('aliases', [])
        candidates = [key, normalized(keyword), key.split('|', 1)[0].strip()] + [normalized(a) for a in aliases]
        existing = state['by_key'].get(key) or next((state['by_term'][x] for x in candidates if x in state['by_term']), None)
        history_hit = next((x for x in candidates if x in history_terms), None)
        explicit_duplicate = first(rec, 'duplicate_of', 'history_match', 'skip_reason')
        if existing:
            action = '避雷已存在' if '避雷' in str(existing['status']) else '已存在'
            duplicate_note = f"命中数据库第{existing['row']}行：{existing['key']}；跳过、不更新"
        elif explicit_duplicate or history_hit or rec.get('include_in_database') is False:
            action = '历史已研究'
            duplicate_note = clean_text(explicit_duplicate or ('命中历史调研词：' + history_hit if history_hit else '源清单明确跳过'))
        else:
            action, duplicate_note = '新增', '数据库及历史调研未精确命中；明显同义由最终清单审核'
        status = classify(rec)
        preview = {'候选编号': rec['_input_ids'], '导入动作': action, '标准方向键': key,
                   '方向原词': keyword, '中文翻译': first(rec, 'chinese', 'cn', '中文翻译', default='n.a. — 未提供翻译'),
                   '调用时间': rec['_call_time'].isoformat(), '来源技能/脚本': rec['_source'],
                   '最近结果': rec['_reason'], '复查状态': status, '重复检查': duplicate_note,
                   '导入摘要': '保留两项原字段与来源；' + PAUSED}
        previews.append(preview)
        if action != '新增':
            skipped.append(preview)
            continue
        rec['_database_status'] = status
        chosen.append(rec)
    return previews, chosen, skipped, invalid


def metric_result(rec):
    # Deliberately do not accept renamed historical share fields as fallback.
    metrics = rec.get('metrics', {})
    parts = []
    for name in ('monthly_search_volume', 'search_result_top3_pages_new_product_3m_count_share'):
        value = rec.get(name, metrics.get(name))
        parts.append(name + '=' + ('缺失（待验证）' if value is None else json.dumps(value, ensure_ascii=False)))
    source_state = first(rec, 'admission_status', 'status', default='待验证')
    return '; '.join(parts) + '; 状态=' + clean_text(source_state)


def values_for(rec, serial):
    cn = clean_text(first(rec, 'chinese', 'cn', '中文翻译', default='n.a. — 未提供翻译'))
    source_bits = ['Sorftime US', rec['_call_time'].isoformat()]
    for key in ('path', 'category', 'node_id', 'page', 'pages', 'page_range', 'source_page', 'source_time_basis', 'request_started_at'):
        if rec.get(key) is not None:
            source_bits.append(key + '=' + clean_text(rec[key]))
    aliases = [x for x in rec.get('aliases', []) if normalized(x) != normalized(rec['_keyword'])]
    if aliases:
        display_aliases = list(dict.fromkeys(map(str, aliases)))
        alias_note = '合并同义词：' + ' / '.join(display_aliases[:3])
        if len(display_aliases) > 3:
            alias_note += f'；另{len(display_aliases) - 3}个'
        alias_note += '；完整别名及各词原指标见本轮标准记录'
        source_bits.append(alias_note)
    source_bits.append('本轮仅执行月搜索量>3000及前三页近3个月新品数占比>12%的数值条件')
    return [serial, rec['_key'], rec['_keyword'], cn,
            rec['_first_call_time'].replace(tzinfo=None), rec['_call_time'].replace(tzinfo=None),
            rec['_source'], metric_result(rec), rec['_database_status'],
            rec['_reason'] + '；' + PAUSED, '；'.join(source_bits)]


def cell_xml(column, row, style, value, epoch):
    address = f'{column}{row}'
    if isinstance(value, dt.datetime):
        number = to_excel(value, epoch)
        content = f'<v>{number:.12f}</v>'
        kind = ''
    elif isinstance(value, (float, int)) and not isinstance(value, bool):
        if not math.isfinite(value):
            raise ValueError('不可写入非有限数值')
        content, kind = f'<v>{value}</v>', ''
    else:
        text = escape(clean_text(value))
        content, kind = f'<is><t xml:space="preserve">{text}</t></is>', ' t="inlineStr"'
    return f'<c r="{address}" s="{style}"{kind}>{content}</c>'


def append_xml(state, imported):
    new_rows = []
    for rec in imported:
        row, values = rec['row'], rec['values']
        styles = list(state['styles'])
        styles[8] = state['status_styles'].get(values[8], styles[8])
        height = max(180, min(300, 120 + int(max(len(str(values[i])) for i in (7, 9, 10)) / 4)))
        cells = ''.join(cell_xml(chr(65 + i), row, styles[i], value, state['epoch']) for i, value in enumerate(values))
        new_rows.append(f'<row r="{row}" ht="{height}" customHeight="1" spans="1:11">{cells}</row>')
    xml = state['xml']
    if xml.count(b'</sheetData>') != 1:
        raise ValueError('sheetData结构不明确')
    xml = xml.replace(b'</sheetData>', ''.join(new_rows).encode('utf-8') + b'</sheetData>', 1)
    dim = re.search(rb'<dimension\b[^>]*\bref="([^"]+)"[^>]*/>', xml)
    if dim:
        old_range = dim.group(1).decode()
        start = old_range.split(':')[0]
        end_col = re.sub(r'\d+', '', old_range.split(':')[-1])
        if openpyxl.utils.column_index_from_string(end_col) < 11:
            end_col = 'K'
        new_dim = f'{start}:{end_col}{imported[-1]["row"]}'.encode()
        xml = xml[:dim.start(1)] + new_dim + xml[dim.end(1):]
    ET.fromstring(xml)
    if ROW_RX.findall(xml)[:len(state['xml_rows'])] != state['xml_rows']:
        raise AssertionError('历史XML行发生变化')
    return xml


def package(source, path, sheet_path, xml):
    with zipfile.ZipFile(io.BytesIO(source)) as source_zip, zipfile.ZipFile(path, 'w') as target_zip:
        target_zip.comment = source_zip.comment
        for entry in source_zip.infolist():
            target_zip.writestr(entry, xml if entry.filename == sheet_path else source_zip.read(entry.filename))


def validate(source, path, before, imported):
    after_bytes = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(source)) as a, zipfile.ZipFile(io.BytesIO(after_bytes)) as b:
        if a.namelist() != b.namelist():
            raise AssertionError('ZIP包部件清单发生变化')
        unchanged = 0
        for name in a.namelist():
            if name != before['sheet_path']:
                if a.read(name) != b.read(name):
                    raise AssertionError('非方向表部件发生变化：' + name)
                unchanged += 1
        xml_rows = ROW_RX.findall(b.read(before['sheet_path']))
        if xml_rows[:len(before['xml_rows'])] != before['xml_rows']:
            raise AssertionError('历史行XML变化')
    after = workbook_state(after_bytes)
    if before['sheet_names'] != after['sheet_names']:
        raise AssertionError('工作表顺序变化')
    if len(after['records']) != len(before['records']) + len(imported):
        raise AssertionError('新增行数不匹配')
    for old, current in zip(before['records'], after['records']):
        if old != current:
            raise AssertionError(f"旧行内容或序号发生变化：{old['row']}")
    for expected, actual in zip(imported, after['records'][-len(imported):]):
        if expected['row'] != actual['row'] or expected['values'][:4] != actual['values'][:4]:
            raise AssertionError('新增行内容或行号不匹配')
        for ci in (4, 5):
            if not isinstance(actual['values'][ci], dt.datetime):
                raise AssertionError('日期没有保存为typed datetime')
            # Excel doubles and openpyxl round to millisecond precision.
            if abs((actual['values'][ci] - expected['values'][ci]).total_seconds()) > .002:
                raise AssertionError('实际调用日期时间不匹配')
        if actual['values'][6:] != expected['values'][6:]:
            raise AssertionError('新增来源/结果/状态/备注不匹配')
    return {'unchanged_package_parts': unchanged, 'old_xml_rows_unchanged': len(before['xml_rows']),
            'old_serials_unchanged': True, 'all_keys_unique': True, 'typed_dates_verified': True,
            'product_and_supply_sheets_unchanged': True, 'database_sha256_after': digest(after_bytes)}


@contextlib.contextmanager
def exclusive_snapshot(path):
    if os.name != 'nt':
        import fcntl
        with path.open('rb') as stream:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield stream.read()
        return
    import ctypes
    import msvcrt
    from ctypes import wintypes
    create = ctypes.WinDLL('kernel32', use_last_error=True).CreateFileW
    create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    create.restype = wintypes.HANDLE
    # Disallow other reads/writes, allow replacement while our old-file handle
    # remains open. Excel or another writer holding the file makes this fail.
    handle = create(str(path), 0x80000000, 0x4, None, 3, 0x80, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    fd = msvcrt.open_osfhandle(handle, os.O_RDONLY)
    with os.fdopen(fd, 'rb') as stream:
        yield stream.read()


def atomic_replace_existing(temporary, destination):
    if os.name != 'nt':
        os.replace(temporary, destination)
        return
    # ReplaceFileW supports replacement while the target snapshot handle is
    # still open with FILE_SHARE_DELETE. MoveFileExW (used by os.replace) does
    # not reliably allow that combination on Windows.
    import ctypes
    from ctypes import wintypes
    replace = ctypes.WinDLL('kernel32', use_last_error=True).ReplaceFileW
    replace.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                        wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID)
    replace.restype = wintypes.BOOL
    if not replace(str(destination), str(temporary), None, 0, None, None):
        raise ctypes.WinError(ctypes.get_last_error())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=RUN / 'final-records.json')
    parser.add_argument('--database', type=Path, default=DEFAULT_DB)
    parser.add_argument('--output-dir', type=Path, default=RUN)
    parser.add_argument('--history-file', type=Path, default=RUN / 'history-index.json')
    parser.add_argument('--commit', action='store_true')
    parser.add_argument('--ignore-history-file', action='store_true', help='For isolated synthetic validation only')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(LOCAL)
    supplied = json.loads(args.input.read_text(encoding='utf-8-sig'))
    records = supplied if isinstance(supplied, list) else supplied['records']
    if not isinstance(records, list):
        raise ValueError('final-records.json必须为数组或包含records数组')
    source = args.database.read_bytes()
    before = workbook_state(source)
    history_terms = set()
    history_file = args.history_file
    if not args.ignore_history_file:
        if not history_file.exists():
            raise FileNotFoundError('缺少写前历史索引；不能静默跳过既有调研查重：' + str(history_file))
        historical = json.loads(history_file.read_text(encoding='utf-8-sig'))
        if not isinstance(historical.get('normalized_terms'), list):
            raise ValueError('历史索引必须包含normalized_terms数组')
        history_terms = {normalized(value) for value in historical['normalized_terms'] if normalized(value)}
    previews, chosen, skipped, invalid = make_preview(records, before, now, history_terms)
    imported = []
    for i, rec in enumerate(chosen, 1):
        values = values_for(rec, before['max_serial'] + i)
        imported.append({'candidate_ids': rec['_input_ids'], 'row': before['last_row'] + i,
                         'serial': values[0], 'keyword': rec['_keyword'], 'direction_key': rec['_key'],
                         'values': values})
    result = {'database': str(args.database), 'input': str(args.input), 'input_sha256': digest(args.input.read_bytes()),
              'source_call_requirement': 'actual Sorftime US result with attributable time; supplied final records reviewed by parent',
              'preview_time': now.isoformat(), 'rolling_cutoff': (now - dt.timedelta(hours=24)).isoformat(),
              'database_sha256_before': digest(source), 'source_rows': len(records), 'preview': previews,
              'new_direction_count': len(chosen), 'updated': 0, 'skipped_count': len(skipped),
              'non_importable_count': len(invalid), 'skipped': skipped, 'non_importable': invalid,
              'records': imported, 'status': 'preview_only', 'database_written': False,
              'authorization': '当前自动任务明确授权导入本轮全部实际查询方向；内部预览后执行，不要求再次批准'}
    dump(args.output_dir / 'preview.json', result)
    if not args.commit:
        print(json.dumps({'status': 'preview_only', 'new': len(chosen), 'skipped': len(skipped), 'invalid': len(invalid)}, ensure_ascii=False))
        return
    if not imported:
        result['status'] = 'no_new_rows'
        dump(args.output_dir / 'result.json', result)
        print(json.dumps({'status': 'no_new_rows', 'skipped': len(skipped), 'invalid': len(invalid)}, ensure_ascii=False))
        return
    xml = append_xml(before, imported)
    temporary = args.database.with_name(args.database.name + '.direction-run.tmp')
    if temporary.exists():
        raise FileExistsError('已有未处理临时输出，请先检查：' + str(temporary))
    try:
        package(source, temporary, before['sheet_path'], xml)
        validation = validate(source, temporary, before, imported)
        backup = args.output_dir / 'database-before-import.xlsx'
        if backup.exists():
            raise FileExistsError('本轮备份已存在；拒绝覆盖或重复导入：' + str(backup))
        with exclusive_snapshot(args.database) as latest:
            if digest(latest) != digest(source):
                raise RuntimeError('工作库发生并发变化；已停止写入，请重新预览')
            backup.write_bytes(latest)
            if digest(backup.read_bytes()) != digest(source):
                raise AssertionError('写前备份校验失败')
            atomic_replace_existing(temporary, args.database)
        # Reopen the actual destination, not just the temporary output.
        validation = validate(source, args.database, before, imported)
        result.update(validation)
        result.update({'status': 'imported', 'database_written': True, 'imported': len(imported),
                       'written_rows': [imported[0]['row'], imported[-1]['row']],
                       'fixed_serials': [imported[0]['serial'], imported[-1]['serial']],
                       'backup': str(backup), 'completed_at': dt.datetime.now(LOCAL).isoformat()})
        dump(args.output_dir / 'result.json', result)
        print(json.dumps({k: result[k] for k in ('status', 'imported', 'skipped_count', 'non_importable_count', 'written_rows', 'database_sha256_after')}, ensure_ascii=False))
    finally:
        if temporary.exists():
            temporary.unlink()


if __name__ == '__main__':
    main()

