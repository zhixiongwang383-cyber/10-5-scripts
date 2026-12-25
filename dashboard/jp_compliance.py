"""日本站上新前的人工核查线索。仅匹配商品名、译名和核心词，未命中不代表合规。"""

import re
import unicodedata


CHECKS = [
    dict(id="pse", label="电气用品 · PSE",
         hint="按额定参数分别核对主机、电源适配器和电池是否在指定目录内。适用时核验技术标准、检验记录及 PSE 标识。",
         url="https://www.meti.go.jp/policy/consumer/seian/denan/file/PSE_gaiyo.pdf"),
    dict(id="radio", label="无线设备 · 技適",
         hint="确认是否发射无线电波。按日本使用频段和实际模块型号核对技適标志、认证编号及适用范围。",
         url="https://www8.cao.go.jp/kisei-kaikaku/kisei/meeting/wg/2501_04startup/260319/startup12_01.pdf#page=10"),
    dict(id="child", label="儿童用品 · 子供 PSC",
         hint="按设计用途、适龄及制造或进口日期核对。重点查看未满 3 岁用玩具、婴儿床等对应的安全标准、警示和标识要求。",
         url="https://www.meti.go.jp/product_safety/kodomo/kodomopsc.html"),
    dict(id="psc", label="特定消费品 · PSC",
         hint="核对是否属于指定产品。磁性玩具、吸水膨胀玩具等需按结构、尺寸和性能判断适用范围。",
         url="https://www.meti.go.jp/policy/consumer/seian/shouan/contents/psc-kodomopdc-leaflet.pdf"),
    dict(id="psImport", label="海外直销 · PS",
         hint="如属 PS 标志对象且境外卖家不经日本进口商直接销售给日本消费者，核对特定进口事业者申报和日本国内管理人。",
         url="https://www.meti.go.jp/product_safety/tokuteiyunyu/tokuteiyunyu.html"),
    dict(id="food", label="食品卫生 · 进口申报",
         hint="商业进口食品、食品接触器具及包装、指定婴幼儿玩具，先向日本检疫所核对进口申报及检验资料。",
         url="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000144562.html"),
    dict(id="resin", label="食品接触材料",
         hint="核实接触食品的各层材质。涉及合成树脂时核对日本正面清单适用范围、使用条件和供应商材料证明。",
         url="https://www.caa.go.jp/policies/policy/standards_evaluation/appliance/positive_list_new/"),
    dict(id="pharma", label="药机法 · 准入",
         hint="核对配方、预期用途及在日本的产品分类。确认商业进口和上市所需的经营许可、品目批准或备案。",
         url="https://www.pmda.go.jp/files/000268365.pdf#page=2"),
    dict(id="medicalAds", label="药机法 · 宣称",
         hint="逐项复核商品页、图片及广告中的功效描述，排查夸大宣传和未经批准的医药品、医疗器械广告。",
         url="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/kenkou_iryou/iyakuhin/koukokukisei/index.html"),
    dict(id="label", label="家庭用品 · 日文标签",
         hint="查消费者厅指定品目表。按品类核实日文标注的材质、使用或洗护说明、标示责任方及联系方式。",
         url="https://www.caa.go.jp/policies/policy/representation/household_goods/list/"),
    dict(id="claims", label="景品表示法 · 宣传依据",
         hint="核对排名、比较和功效表述，留存与具体型号、使用条件及宣传内容一致的测试或调查依据。",
         url="https://www.caa.go.jp/policies/policy/representation/fair_labeling/faq/representation/"),
]

# 只排除明确的收纳、保护配件短语，不跳过整行，保留套装内其他商品的线索。
_ACCESSORY = re.compile(
    r"食器棚|タオルバー|吸管刷|奶瓶刷|哺乳(?:瓶|びん)ブラシ|"
    r"(?:モバイルバッテリー|充電器|充电器|充电宝|(?:bluetooth|ワイヤレス)イヤホン|蓝牙耳机|wi[-‐]?fiルーター|"
    r"化粧品|化妆品|コスメ|おもちゃ|玩具|水筒|弁当箱|食器|餐具|タオル|毛巾|ベビーカー|婴儿车|ドライヤー|"
    r"コンタクトレンズ|隐形眼镜|サングラス|太阳镜|電源タップ|插线板|血圧計|血压计)"
    r"(?:専用|用|の)?(?:収納|收纳|ケース|カバー|スタンド|ホルダー|ラック|ポーチ|掛け|ハンガー|保护套|支架|挂架|置物架)"
)
_TOY = r"おもちゃ|オモチャ|玩具|知育トイ|積み木|ガラガラ|歯固め|牙胶|摇铃|ぬいぐるみ|毛绒公仔"
_CONTACT = (r"食器(?!用洗剤)|弁当箱|ランチボックス|水筒|タンブラー|マグカップ|保存容器|調理器具|まな板|製氷皿|哺乳(?:瓶|びん)|"
            r"餐具|便当盒|饭盒|保鲜盒|保温杯|水杯|食品接触|食品用容器|砧板|奶瓶|フライパン|ストロー|吸管|圧力鍋|压力锅")
_DRUG = (r"化粧品|化粧水|美容液|スキンケア|日焼け止め|シャンプー|薬用|医薬|医療機器|化妆品|护肤|精华液|防晒霜|"
         r"洗发水|药用|医疗器械|医药品|血圧計|血压计|体温計|体温计|コンタクトレンズ|隐形眼镜")
_PATTERNS = {
    "pse": r"モバイルバッテリー|リチウムイオン電池|充電器|acアダプタ|電源タップ|延長コード|電気ケトル|ドライヤー|"
           r"電気毛布|led電球|充电宝|移动电源|锂电池|充电器|电源适配器|插线板|电热水壶|吹风机|电热毯|pseマーク",
    "radio": r"bluetooth|ブルートゥース|wi[-‐−]?fi|ワイヤレス(?:イヤホン|マウス|マイク|キーボード|スピーカー)|"
             r"無線(?:機|lan|マウス)|トランシーバー|技適|蓝牙|无线(?:耳机|鼠标|麦克风|键盘|音箱|路由)|对讲机",
    "child": _TOY + r"|ベビーベッド|ベビーカー|ベッドガード|乳幼児用ベッド|婴儿床|婴儿推车|婴儿车|幼儿床护栏",
    "psc": r"マグネットボール|磁石製娯楽用品|吸水性合成樹脂製玩具|磁力球|吸水珠|水精灵|圧力鍋|压力锅|"
           r"乗車用ヘルメット|摩托车头盔|登山用ロープ|レーザーポインター|激光笔",
    "food": _CONTACT + "|" + _TOY + r"|サプリメント|健康食品|食品添加物|婴儿食品|膳食补充剂",
    "resin": _CONTACT,
    "pharma": _DRUG,
    "medicalAds": _DRUG + r"|治療|治疗|治愈|治癒|痛み止め|止痛|消炎|発毛|育毛|生发|血行促進",
    "label": r"タオル|毛巾|靴下|袜子|シャツ|衬衫|エプロン|围裙|カーテン|窗帘|下着|内衣|毛布|毛毯|手袋|手套|"
             r"サングラス|太阳镜|合成洗剤|洗衣液|漂白剤|漂白剂|水筒|弁当箱|便当盒|食器|餐具|まな板|砧板",
    "claims": (r"抗菌|殺菌|杀菌|除菌|滅菌|灭菌|完全防水|no\.?1(?!\d)|売上第?1位|销量第一|满意度第一|"
               r"監修|専門家推薦|掲載|スキミング防止|rfidブロック|磁気遮断|無痛|痛くない|消臭|防臭|防カビ|uvカット"),
}


def flags(*texts):
    """各字段分别做宽窄字符和空格归一，按核查清单顺序返回去重结果。"""
    terms = [_ACCESSORY.sub(" ", "".join(unicodedata.normalize("NFKC", t).lower().split()))
             for t in texts if isinstance(t, str) and t]
    hits = {key for key, pattern in _PATTERNS.items() if any(re.search(pattern, term) for term in terms)}
    if hits.intersection({"pse", "child", "psc"}):
        hits.add("psImport")
    return [check.copy() for check in CHECKS if check["id"] in hits]
