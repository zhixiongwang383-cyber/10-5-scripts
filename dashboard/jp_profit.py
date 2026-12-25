"""日本站按每个广告订单售出一件计算边际贡献。费率用百分点，汇率用 JPY/CNY。"""

from decimal import Decimal


_LABELS = {
    "price": "成交价", "fba": "FBA 配送费", "cost": "采购成本", "freight": "头程",
    "fx": "汇率", "tax": "税费预留", "other": "其他费用",
    "commissionFee": "佣金金额", "commission": "有效佣金率", "cpc": "CPC", "cvr": "广告转化率",
}


def _valid(key, value):
    upper = 100 if key in ("commission", "cvr") else 10**12
    lower = 1e-8 if key in ("price", "fx") else 0
    if type(value) not in (int, float) or not lower <= value <= upper:
        return False
    return key != "cvr" or value == 0 or value >= 1e-8


def checked_scenario(fields):
    """只持久化手工输入的参数，明确清空的售价或配送费不从商品回填。"""
    if not isinstance(fields, dict) or fields.keys() - _LABELS.keys():
        raise ValueError("日本站测算参数无效")
    for key, value in fields.items():
        if value is not None and not _valid(key, value):
            raise ValueError(f"请检查{_LABELS[key]}。售价和汇率须为正，费用非负，百分比在 0 到 100 之间。")
    return dict(fields)


def calculate(product, fields):
    values = checked_scenario(fields)
    for key in ("price", "fba"):
        if _valid(key, product.get(key)):
            values.setdefault(key, product[key])
    amounts = {k: Decimal(str(v)) for k, v in values.items() if v is not None}
    price, cvr, cpc = (amounts.get(k) for k in ("price", "cvr", "cpc"))
    missing = [_LABELS[k] for k in ("price", "fba", "cost", "freight", "fx", "tax", "other")
               if k not in amounts]
    fee = amounts.get("commissionFee")
    if fee is None:
        if "commission" not in amounts:
            missing.append("佣金金额或有效佣金率")
        elif price is not None:
            fee = price * amounts["commission"] / 100

    before = break_cpc = break_cvr = ad_cost = profit = margin = yuan = None
    if not missing:
        landed = (amounts["cost"] + amounts["freight"]) * amounts["fx"]
        before = price - landed - fee - amounts["fba"] - amounts["tax"] - amounts["other"]
        if cvr and before >= 0:
            break_cpc = before * cvr / 100
        if cpc is not None and before > 0:
            break_cvr = cpc * 100 / before
    if cpc is None:
        missing.append("CPC")
    if not cvr:
        missing.append("大于零的广告转化率")
    elif cpc is not None:
        ad_cost = cpc * 100 / cvr
        if before is not None:
            profit = before - ad_cost
            margin = profit * 100 / price
            yuan = profit / amounts["fx"]
    results = dict(beforeAds=before, commissionFee=fee, breakCpc=break_cpc, breakCvr=break_cvr, adCost=ad_cost,
                   profit=profit, margin=margin, profitCny=yuan)
    return {key: float(value) if value is not None else None for key, value in results.items()} | {"missing": missing}
