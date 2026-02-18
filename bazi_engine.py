#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
八字排盘核心引擎 (BaZi Core Engine)
精确计算四柱八字、藏干、十神、大运、流年、流月等全部命理数据。
"""

import json
import math
from datetime import date, datetime, timedelta

# ═══════════════════════════════════════════════════════════════
# 一、基础常量
# ═══════════════════════════════════════════════════════════════

TIANGAN = ["甲","乙","丙","丁","戊","己","庚","辛","壬","癸"]
DIZHI   = ["子","丑","寅","卯","辰","巳","午","未","申","酉","戌","亥"]

WUXING_GAN = {"甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土",
              "庚":"金","辛":"金","壬":"水","癸":"水"}
YINYANG_GAN = {"甲":"阳","乙":"阴","丙":"阳","丁":"阴","戊":"阳","己":"阴",
               "庚":"阳","辛":"阴","壬":"阳","癸":"阴"}
WUXING_ZHI = {"子":"水","丑":"土","寅":"木","卯":"木","辰":"土","巳":"火",
              "午":"火","未":"土","申":"金","酉":"金","戌":"土","亥":"水"}

CANGGAN = {
    "子":["癸"],           "丑":["己","癸","辛"],   "寅":["甲","丙","戊"],
    "卯":["乙"],           "辰":["戊","乙","癸"],   "巳":["丙","庚","戊"],
    "午":["丁","己"],       "未":["己","丁","乙"],   "申":["庚","壬","戊"],
    "酉":["辛"],           "戌":["戊","辛","丁"],   "亥":["壬","甲"]
}

NAYIN_60 = [
    "海中金","海中金","炉中火","炉中火","大林木","大林木",
    "路旁土","路旁土","剑锋金","剑锋金","山头火","山头火",
    "涧下水","涧下水","城头土","城头土","白蜡金","白蜡金",
    "杨柳木","杨柳木","泉中水","泉中水","屋上土","屋上土",
    "霹雳火","霹雳火","松柏木","松柏木","长流水","长流水",
    "砂石金","砂石金","山下火","山下火","平地木","平地木",
    "壁上土","壁上土","金箔金","金箔金","覆灯火","覆灯火",
    "天河水","天河水","大驿土","大驿土","钗钏金","钗钏金",
    "桑柘木","桑柘木","大溪水","大溪水","沙中土","沙中土",
    "天上火","天上火","石榴木","石榴木","大海水","大海水"
]

SHIER_CHANGSHENG = ["长生","沐浴","冠带","临官","帝旺","衰","病","死","墓","绝","胎","养"]

# 阳干长生起点(地支index): 甲→亥(11), 丙戊→寅(2), 庚→巳(5), 壬→申(8)
# 阴干长生起点(地支index,逆行): 乙→午(6), 丁己→酉(9), 辛→子(0), 癸→卯(3)
CHANGSHENG_START = {
    "甲":11, "丙":2, "戊":2, "庚":5, "壬":8,
    "乙":6,  "丁":9, "己":9, "辛":0, "癸":3
}

# ═══════════════════════════════════════════════════════════════
# 二、节气数据（精确到小时，1900-2100年常用范围用算法覆盖）
# 这里提供精确节气计算的简化版本，使用寿星天文历算法
# ═══════════════════════════════════════════════════════════════

# 节 (用于月柱分界，共12节):
# 立春、惊蛰、清明、立夏、芒种、小暑、立秋、白露、寒露、立冬、大雪、小寒
# 对应月支: 寅、卯、辰、巳、午、未、申、酉、戌、亥、子、丑

# 精确节气表(部分年份示例，实际使用中应由算法计算)
# 格式: {年: [(月,日,时,分), ...]} 12个节
# 这里采用寿星万年历算法的简化版

def _solar_term_jd(year, term_index):
    """
    计算指定年份第N个节气的儒略日(近似算法)。
    term_index: 0=小寒, 1=大寒, 2=立春, ..., 23=大寒(次年)
    基于Jean Meeus《天文算法》简化。
    """
    y = year + (term_index * 15.0 + 15.0) / 360.0
    # 太阳黄经 = term_index * 15 度 (从春分0度开始的偏移)
    # 这里用经验公式近似
    jd_base = 2451259.428  # 2000-01-06 小寒近似JD
    
    # 每年365.2422天，每个节气约15.218天
    T = (year - 2000) + (term_index - 0) * (15.218425 / 365.2422)
    jd = jd_base + T * 365.2422
    
    return jd

def _jd_to_datetime(jd):
    """儒略日转datetime(近似)"""
    # J2000.0 = 2451545.0 = 2000-01-01T12:00 UTC
    delta = jd - 2451545.0
    dt = datetime(2000, 1, 1, 12, 0, 0) + timedelta(days=delta)
    return dt

# 预计算的精确节气数据(关键年份,UTC+8)
# 每年12个"节"(不是"气")的日期
# 格式: (月, 日) — 小时级精度对月柱影响不大，此处取日
JIEQI_DATA = {
    # 每年12个"节"(非"气")的近似日期: 立春,惊蛰,清明,立夏,芒种,小暑,立秋,白露,寒露,立冬,大雪,小寒(次年1月)
    1980: [(2,5),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,6)],
    1981: [(2,4),(3,5),(4,5),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    1982: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    1983: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,9),(11,8),(12,7),(1,6)],
    1984: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,6)],
    1985: [(2,4),(3,5),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,5)],
    1986: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    1987: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,9),(11,7),(12,7),(1,6)],
    1988: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    1989: [(2,4),(3,5),(4,5),(5,5),(6,6),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    1990: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    1991: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,9),(11,8),(12,7),(1,6)],
    1992: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    1993: [(2,4),(3,5),(4,5),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    1994: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,6)],
    1995: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,9),(11,8),(12,7),(1,6)],
    1996: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    1997: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    1998: [(2,4),(3,6),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,6)],
    1999: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2000: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2001: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2002: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,7),(12,7),(1,6)],
    2003: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2004: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2005: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2006: [(2,4),(3,6),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,6)],
    2007: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2008: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,6)],
    2009: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2010: [(2,4),(3,6),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,6)],
    2011: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2012: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2013: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2014: [(2,4),(3,6),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,6)],
    2015: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2016: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2017: [(2,3),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2018: [(2,4),(3,5),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,5)],
    2019: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2020: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,6),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2021: [(2,3),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2022: [(2,4),(3,5),(4,5),(5,5),(6,6),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2023: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2024: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,6),(8,7),(9,7),(10,8),(11,7),(12,6),(1,5)],
    2025: [(2,3),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2026: [(2,4),(3,5),(4,5),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2027: [(2,4),(3,6),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,6)],
    2028: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,6),(8,7),(9,7),(10,8),(11,7),(12,6),(1,5)],
    2029: [(2,3),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2030: [(2,4),(3,5),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,5)],
    2031: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
    2032: [(2,4),(3,5),(4,4),(5,5),(6,5),(7,6),(8,7),(9,7),(10,8),(11,7),(12,6),(1,5)],
    2033: [(2,3),(3,5),(4,4),(5,5),(6,5),(7,7),(8,7),(9,7),(10,8),(11,7),(12,7),(1,5)],
    2034: [(2,4),(3,5),(4,5),(5,5),(6,6),(7,7),(8,7),(9,8),(10,8),(11,7),(12,7),(1,5)],
    2035: [(2,4),(3,6),(4,5),(5,6),(6,6),(7,7),(8,8),(9,8),(10,8),(11,8),(12,7),(1,6)],
}

def _get_jieqi_for_year(year):
    """获取某年12个节的日期，如果没有预存数据则用最近年份近似"""
    if year in JIEQI_DATA:
        return JIEQI_DATA[year]
    # 找最近的已知年份
    known_years = sorted(JIEQI_DATA.keys())
    closest = min(known_years, key=lambda y: abs(y - year))
    return JIEQI_DATA[closest]


# ═══════════════════════════════════════════════════════════════
# 三、核心计算函数
# ═══════════════════════════════════════════════════════════════

def jdn(y, m, d):
    """计算儒略日数(Julian Day Number)"""
    a = (14 - m) // 12
    y1 = y + 4800 - a
    m1 = m + 12 * a - 3
    return d + (153*m1+2)//5 + 365*y1 + y1//4 - y1//100 + y1//400 - 32045

def day_ganzhi(y, m, d):
    """通过儒略日计算日干支序号"""
    j = jdn(y, m, d)
    gan_idx = (j + 9) % 10
    zhi_idx = (j + 1) % 12
    return gan_idx, zhi_idx

def gz_index(gan, zhi):
    """干支转60甲子序号(0-59)"""
    gi = TIANGAN.index(gan)
    zi = DIZHI.index(zhi)
    for n in range(60):
        if n % 10 == gi and n % 12 == zi:
            return n
    return -1

def nayin(gan, zhi):
    """获取纳音"""
    idx = gz_index(gan, zhi)
    return NAYIN_60[idx] if 0 <= idx < 60 else ""

def shishen(rizhu_gan, other_gan):
    """
    计算十神关系。
    rizhu_gan: 日主天干
    other_gan: 待查天干
    返回: 十神名称字符串
    """
    if rizhu_gan == other_gan:
        return "比肩"
    
    rw = WUXING_GAN[rizhu_gan]
    ow = WUXING_GAN[other_gan]
    ry = YINYANG_GAN[rizhu_gan]
    oy = YINYANG_GAN[other_gan]
    same_yy = (ry == oy)
    
    sheng_wo = {"木":"水","火":"木","土":"火","金":"土","水":"金"}
    wo_sheng = {"木":"火","火":"土","土":"金","金":"水","水":"木"}
    ke_wo   = {"木":"金","火":"水","土":"木","金":"火","水":"土"}
    wo_ke   = {"木":"土","火":"金","土":"水","金":"木","水":"火"}
    
    if rw == ow:
        return "比肩" if same_yy else "劫财"
    elif sheng_wo[rw] == ow:
        return "偏印" if same_yy else "正印"
    elif wo_sheng[rw] == ow:
        return "食神" if same_yy else "伤官"
    elif ke_wo[rw] == ow:
        return "七杀" if same_yy else "正官"
    elif wo_ke[rw] == ow:
        return "偏财" if same_yy else "正财"
    return "?"

def changsheng(ri_gan, zhi):
    """计算日主在某地支的十二长生状态"""
    is_yang = YINYANG_GAN[ri_gan] == "阳"
    start = CHANGSHENG_START[ri_gan]
    zi_idx = DIZHI.index(zhi)
    if is_yang:
        pos = (zi_idx - start) % 12
    else:
        pos = (start - zi_idx) % 12
    return SHIER_CHANGSHENG[pos]


# ═══════════════════════════════════════════════════════════════
# 四、月柱计算
# ═══════════════════════════════════════════════════════════════

def calc_month_pillar(year, month, day, year_gan):
    """
    计算月柱。
    需要节气数据来确定月支，再用年上起月法确定月干。
    """
    jieqi = _get_jieqi_for_year(year)
    # jieqi[0]=立春, [1]=惊蛰, ..., [11]=小寒(次年1月)
    # 对应月支: 寅(2), 卯(3), 辰(4), 巳(5), 午(6), 未(7), 申(8), 酉(9), 戌(10), 亥(11), 子(0), 丑(1)
    
    month_zhi_seq = [2,3,4,5,6,7,8,9,10,11,0,1]  # 寅卯辰巳午未申酉戌亥子丑
    
    # 判断在哪个节之间
    target_md = (month, day)
    month_idx = -1
    
    for i in range(12):
        jie_md = tuple(jieqi[i])
        if i < 11:
            next_jie_md = tuple(jieqi[i+1])
        else:
            # 最后一个(小寒)到次年立春
            next_jie_md = (13, 1)  # 虚拟大值
        
        # 处理跨年节气(小寒在次年1月，大雪在12月)
        jie_m, jie_d = jie_md
        
        if i == 11:  # 小寒(次年1月) → 丑月
            # 小寒到立春(次年)
            next_year_jieqi = _get_jieqi_for_year(year + 1)
            next_lichun = tuple(next_year_jieqi[0])
            if month == 1 and jie_d <= day:
                # 在小寒之后
                if day < next_lichun[1] or month < next_lichun[0]:
                    month_idx = 11
                    break
            continue
        
        if i == 10:  # 大雪(12月) → 子月
            if month == 12 and jie_d <= day:
                next_jie = tuple(jieqi[11])  # 小寒
                if next_jie[0] == 1:  # 小寒在次年1月
                    month_idx = 10
                    break
                elif month < next_jie[0] or (month == next_jie[0] and day < next_jie[1]):
                    month_idx = 10
                    break
            continue
        
        # 普通月份
        if jie_m == month and day >= jie_d:
            if i + 1 < 12:
                nm, nd = jieqi[i+1]
                if month < nm or (month == nm and day < nd):
                    month_idx = i
                    break
            else:
                month_idx = i
                break
        elif jie_m < month:
            # 检查是否还没到下一个节
            if i + 1 < 12:
                nm, nd = jieqi[i+1]
                if month < nm or (month == nm and day < nd):
                    month_idx = i
                    break
    
    # 处理立春前(1月大部分时间属于前一年的丑月)
    if month_idx == -1:
        # 可能在小寒之后立春之前，或者在上一年大雪之后小寒之前
        if month == 1:
            # 检查小寒
            prev_jieqi = _get_jieqi_for_year(year - 1)
            # 前一年的小寒数据
            xiaohan = jieqi[11] if jieqi[11][0] == 1 else prev_jieqi[11]
            lichun = jieqi[0]
            if day >= xiaohan[1]:
                month_idx = 11  # 丑月
            else:
                # 在小寒前，属于前一年的子月
                month_idx = 10
        elif month == 12:
            month_idx = 10  # 大雪后默认子月
        else:
            # 回退到最接近的节
            for i in range(11, -1, -1):
                jm, jd = jieqi[i]
                if jm < month or (jm == month and jd <= day):
                    month_idx = i
                    break
    
    if month_idx == -1:
        month_idx = 0  # 兜底：寅月
    
    month_zhi_idx = month_zhi_seq[month_idx]
    month_zhi = DIZHI[month_zhi_idx]
    
    # 年上起月法
    yg_idx = TIANGAN.index(year_gan)
    base_table = {0:2, 1:4, 2:6, 3:8, 4:0, 5:2, 6:4, 7:6, 8:8, 9:0}
    base = base_table[yg_idx]
    month_offset = (month_zhi_idx - 2) % 12  # 从寅开始数
    month_gan_idx = (base + month_offset) % 10
    month_gan = TIANGAN[month_gan_idx]
    
    return month_gan, month_zhi

def calc_hour_pillar(day_gan, hour, minute=0):
    """
    计算时柱。
    hour: 0-23小时
    """
    # 时支确定
    hour_zhi_map = [
        (23, 1, 0),   # 子时 23:00-01:00 → 子(0)
        (1, 3, 1),    # 丑时 01:00-03:00 → 丑(1)
        (3, 5, 2),    # 寅时
        (5, 7, 3),    # 卯时
        (7, 9, 4),    # 辰时
        (9, 11, 5),   # 巳时
        (11, 13, 6),  # 午时
        (13, 15, 7),  # 未时
        (15, 17, 8),  # 申时
        (17, 19, 9),  # 酉时
        (19, 21, 10), # 戌时
        (21, 23, 11), # 亥时
    ]
    
    hour_zhi_idx = 0
    if hour >= 23 or hour < 1:
        hour_zhi_idx = 0  # 子
    elif hour >= 1 and hour < 3:
        hour_zhi_idx = 1
    elif hour >= 3 and hour < 5:
        hour_zhi_idx = 2
    elif hour >= 5 and hour < 7:
        hour_zhi_idx = 3
    elif hour >= 7 and hour < 9:
        hour_zhi_idx = 4
    elif hour >= 9 and hour < 11:
        hour_zhi_idx = 5
    elif hour >= 11 and hour < 13:
        hour_zhi_idx = 6
    elif hour >= 13 and hour < 15:
        hour_zhi_idx = 7
    elif hour >= 15 and hour < 17:
        hour_zhi_idx = 8
    elif hour >= 17 and hour < 19:
        hour_zhi_idx = 9
    elif hour >= 19 and hour < 21:
        hour_zhi_idx = 10
    elif hour >= 21 and hour < 23:
        hour_zhi_idx = 11
    
    hour_zhi = DIZHI[hour_zhi_idx]
    
    # 日上起时法
    dg_idx = TIANGAN.index(day_gan)
    hour_base = {0:0, 5:0, 1:2, 6:2, 2:4, 7:4, 3:6, 8:6, 4:8, 9:8}
    base = hour_base[dg_idx]
    hour_gan_idx = (base + hour_zhi_idx) % 10
    hour_gan = TIANGAN[hour_gan_idx]
    
    return hour_gan, hour_zhi


# ═══════════════════════════════════════════════════════════════
# 五、神煞计算
# ═══════════════════════════════════════════════════════════════

def calc_shensha(ri_gan, ri_zhi, nian_zhi, all_zhi):
    """计算常见神煞，返回dict"""
    result = {}
    
    # 天乙贵人
    tianyi_map = {
        "甲":["丑","未"],"戊":["丑","未"],"庚":["丑","未"],
        "乙":["子","申"],"己":["子","申"],
        "丙":["亥","酉"],"丁":["亥","酉"],
        "壬":["卯","巳"],"癸":["卯","巳"],
        "辛":["午","寅"]
    }
    ty = tianyi_map.get(ri_gan, [])
    result["天乙贵人"] = {"查法": f"{ri_gan}→{'、'.join(ty)}", "命中": [z for z in all_zhi if z in ty]}
    
    # 太极贵人
    taiji_map = {
        "甲":["子","午"],"乙":["子","午"],"丙":["卯","酉"],"丁":["卯","酉"],
        "戊":["卯","酉"],"己":["卯","酉"],"庚":["丑","未"],"辛":["丑","未"],
        "壬":["子","午"],"癸":["子","午"]
    }
    tj = taiji_map.get(ri_gan, [])
    result["太极贵人"] = {"查法": f"{ri_gan}→{'、'.join(tj)}", "命中": [z for z in all_zhi if z in tj]}
    
    # 文昌贵人
    wenchang_map = {"甲":"巳","乙":"午","丙":"申","丁":"酉","戊":"申",
                    "己":"酉","庚":"亥","辛":"子","壬":"寅","癸":"卯"}
    wc = wenchang_map[ri_gan]
    result["文昌贵人"] = {"查法": f"{ri_gan}→{wc}", "命中": [z for z in all_zhi if z == wc]}
    
    # 华盖
    huagai_map = {"申":"辰","子":"辰","辰":"辰","寅":"戌","午":"戌","戌":"戌",
                  "亥":"未","卯":"未","未":"未","巳":"丑","酉":"丑","丑":"丑"}
    for label, zhi in [("年支", nian_zhi), ("日支", ri_zhi)]:
        hg = huagai_map.get(zhi, "")
        result[f"华盖({label})"] = {"查法": f"{zhi}→{hg}", "命中": [z for z in all_zhi if z == hg]}
    
    # 将星
    jiangxing_map = {"申":"子","子":"子","辰":"子","寅":"午","午":"午","戌":"午",
                     "亥":"卯","卯":"卯","未":"卯","巳":"酉","酉":"酉","丑":"酉"}
    for label, zhi in [("年支", nian_zhi), ("日支", ri_zhi)]:
        js = jiangxing_map.get(zhi, "")
        result[f"将星({label})"] = {"查法": f"{zhi}→{js}", "命中": [z for z in all_zhi if z == js]}
    
    # 驿马
    yima_map = {"申":"寅","子":"寅","辰":"寅","寅":"申","午":"申","戌":"申",
                "亥":"巳","卯":"巳","未":"巳","巳":"亥","酉":"亥","丑":"亥"}
    for label, zhi in [("年支", nian_zhi), ("日支", ri_zhi)]:
        ym = yima_map.get(zhi, "")
        result[f"驿马({label})"] = {"查法": f"{zhi}→{ym}", "命中": [z for z in all_zhi if z == ym]}
    
    # 桃花(咸池)
    taohua_map = {"申":"酉","子":"酉","辰":"酉","寅":"卯","午":"卯","戌":"卯",
                  "亥":"子","卯":"子","未":"子","巳":"午","酉":"午","丑":"午"}
    for label, zhi in [("年支", nian_zhi), ("日支", ri_zhi)]:
        th = taohua_map.get(zhi, "")
        result[f"桃花({label})"] = {"查法": f"{zhi}→{th}", "命中": [z for z in all_zhi if z == th]}
    
    # 禄神
    lu_map = {"甲":"寅","乙":"卯","丙":"巳","丁":"午","戊":"巳",
              "己":"午","庚":"申","辛":"酉","壬":"亥","癸":"子"}
    lu = lu_map[ri_gan]
    result["禄神"] = {"查法": f"{ri_gan}→{lu}", "命中": [z for z in all_zhi if z == lu]}
    
    # 羊刃
    ren_map = {"甲":"卯","乙":"寅","丙":"午","丁":"巳","戊":"午",
               "己":"巳","庚":"酉","辛":"申","壬":"子","癸":"亥"}
    ren = ren_map[ri_gan]
    result["羊刃"] = {"查法": f"{ri_gan}→{ren}", "命中": [z for z in all_zhi if z == ren]}
    
    return result


# ═══════════════════════════════════════════════════════════════
# 六、地支关系计算
# ═══════════════════════════════════════════════════════════════

def calc_dizhi_relations(all_zhi):
    """计算地支之间的合冲刑害关系"""
    result = {"六合":[], "六冲":[], "三合":[], "三会":[], "三刑":[], "自刑":[], "六害":[]}
    
    liuhe = {"子":"丑","丑":"子","寅":"亥","亥":"寅","卯":"戌","戌":"卯",
             "辰":"酉","酉":"辰","巳":"申","申":"巳","午":"未","未":"午"}
    liuchong = {"子":"午","午":"子","丑":"未","未":"丑","寅":"申","申":"寅",
                "卯":"酉","酉":"卯","辰":"戌","戌":"辰","巳":"亥","亥":"巳"}
    liuhai = {"子":"未","未":"子","丑":"午","午":"丑","寅":"巳","巳":"寅",
              "卯":"辰","辰":"卯","申":"亥","亥":"申","酉":"戌","戌":"酉"}
    
    labels = ["年支","月支","日支","时支"]
    
    for i in range(4):
        for j in range(i+1, 4):
            z1, z2 = all_zhi[i], all_zhi[j]
            if liuhe.get(z1) == z2:
                result["六合"].append(f"{labels[i]}{z1}+{labels[j]}{z2}")
            if liuchong.get(z1) == z2:
                result["六冲"].append(f"{labels[i]}{z1}↔{labels[j]}{z2}")
            if liuhai.get(z1) == z2:
                result["六害"].append(f"{labels[i]}{z1}×{labels[j]}{z2}")
    
    # 三合局
    sanhe = [
        ({"申","子","辰"}, "水局"), ({"寅","午","戌"}, "火局"),
        ({"巳","酉","丑"}, "金局"), ({"亥","卯","未"}, "木局"),
    ]
    zhi_set = set(all_zhi)
    for combo, name in sanhe:
        common = combo & zhi_set
        if len(common) == 3:
            result["三合"].append(f"{''.join(common)}三合{name}")
        elif len(common) == 2:
            missing = combo - common
            result["三合"].append(f"{''.join(common)}半合{name}(缺{''.join(missing)})")
    
    # 三会局
    sanhui = [
        ({"寅","卯","辰"}, "木局"), ({"巳","午","未"}, "火局"),
        ({"申","酉","戌"}, "金局"), ({"亥","子","丑"}, "水局"),
    ]
    for combo, name in sanhui:
        common = combo & zhi_set
        if len(common) == 3:
            result["三会"].append(f"{''.join(common)}三会{name}")
        elif len(common) == 2:
            result["三会"].append(f"{''.join(common)}半会{name}")
    
    # 三刑
    if {"丑","戌","未"} <= zhi_set:
        result["三刑"].append("丑戌未三刑(恃势之刑)")
    elif len({"丑","戌","未"} & zhi_set) == 2:
        p = {"丑","戌","未"} & zhi_set
        result["三刑"].append(f"{''.join(p)}部分刑(丑戌未)")
    if {"寅","巳","申"} <= zhi_set:
        result["三刑"].append("寅巳申三刑(无恩之刑)")
    elif len({"寅","巳","申"} & zhi_set) == 2:
        p = {"寅","巳","申"} & zhi_set
        result["三刑"].append(f"{''.join(p)}部分刑(寅巳申)")
    if "子" in zhi_set and "卯" in zhi_set:
        result["三刑"].append("子卯相刑(无礼之刑)")
    
    # 自刑
    for z in ["辰","午","酉","亥"]:
        if all_zhi.count(z) >= 2:
            result["自刑"].append(f"{z}{z}自刑")
    
    return result

def calc_tiangan_relations(all_gan):
    """计算天干五合"""
    wuhe = {"甲":"己","己":"甲","乙":"庚","庚":"乙","丙":"辛","辛":"丙",
            "丁":"壬","壬":"丁","戊":"癸","癸":"戊"}
    he_hua = {"甲己":"土","乙庚":"金","丙辛":"水","丁壬":"木","戊癸":"火"}
    
    labels = ["年干","月干","日干","时干"]
    result = []
    for i in range(4):
        for j in range(i+1, 4):
            g1, g2 = all_gan[i], all_gan[j]
            if wuhe.get(g1) == g2:
                key = g1+g2 if g1+g2 in he_hua else g2+g1
                hua = he_hua.get(key, "")
                result.append(f"{labels[i]}{g1}+{labels[j]}{g2}→合化{hua}")
    return result


# ═══════════════════════════════════════════════════════════════
# 七、空亡计算
# ═══════════════════════════════════════════════════════════════

def calc_kongwang(ri_gan, ri_zhi):
    """计算日柱空亡"""
    gi = TIANGAN.index(ri_gan)
    zi = DIZHI.index(ri_zhi)
    for n in range(60):
        if n % 10 == gi and n % 12 == zi:
            xun_start = (n // 10) * 10
            break
    xun_zhis = [DIZHI[(xun_start + i) % 12] for i in range(10)]
    kong = [z for z in DIZHI if z not in xun_zhis]
    xun_gan = TIANGAN[xun_start % 10]
    xun_zhi = DIZHI[xun_start % 12]
    return {"旬": f"{xun_gan}{xun_zhi}旬", "空亡": kong}


# ═══════════════════════════════════════════════════════════════
# 八、大运计算
# ═══════════════════════════════════════════════════════════════

def calc_dayun(gender, year_gan, month_gan, month_zhi, birth_dt, birth_year):
    """
    计算大运。
    gender: 'male' 或 'female'
    返回: (起运岁, 大运列表)
    """
    yg_yinyang = YINYANG_GAN[year_gan]
    
    # 阳年男命顺排，阴年男命逆排
    # 阳年女命逆排，阴年女命顺排
    if gender == 'male':
        forward = (yg_yinyang == "阳")
    else:
        forward = (yg_yinyang == "阴")
    
    # 起运年龄计算
    jieqi = _get_jieqi_for_year(birth_dt.year)
    mg_idx = TIANGAN.index(month_gan)
    mz_idx = DIZHI.index(month_zhi)
    
    # 找到出生月对应的节气index
    month_zhi_seq = [2,3,4,5,6,7,8,9,10,11,0,1]
    jie_index = month_zhi_seq.index(mz_idx)
    
    # 构建按日历顺序排列的完整节气序列(覆盖出生前后)
    prev_jieqi = _get_jieqi_for_year(birth_dt.year - 1)
    curr_jieqi = _get_jieqi_for_year(birth_dt.year)
    next_yr_jieqi = _get_jieqi_for_year(birth_dt.year + 1)
    
    # 所有节气按日历日期排列: (datetime, month_index)
    all_jie_dates = []
    for yr, jq in [(birth_dt.year - 1, prev_jieqi), (birth_dt.year, curr_jieqi), (birth_dt.year + 1, next_yr_jieqi)]:
        for idx, (jm, jd_val) in enumerate(jq):
            if idx == 11 and jm == 1:  # 小寒在次年1月
                jie_dt = datetime(yr + 1, jm, jd_val)
            else:
                jie_dt = datetime(yr, jm, jd_val)
            all_jie_dates.append(jie_dt)
    
    all_jie_dates = sorted(set(all_jie_dates))
    
    # 找到出生日前后最近的两个节气
    prev_jie_dt = None
    next_jie_dt = None
    for jdt in all_jie_dates:
        if jdt <= birth_dt:
            prev_jie_dt = jdt
        elif next_jie_dt is None:
            next_jie_dt = jdt
    
    if forward:
        if next_jie_dt:
            diff_days = (next_jie_dt - birth_dt).total_seconds() / 86400
        else:
            diff_days = 15  # fallback
    else:
        if prev_jie_dt:
            diff_days = (birth_dt - prev_jie_dt).total_seconds() / 86400
        else:
            diff_days = 15
    
    qiyun_age = max(1, round(abs(diff_days) / 3))
    
    # 排大运干支
    dayun_list = []
    for i in range(1, 10):
        if forward:
            dg = TIANGAN[(mg_idx + i) % 10]
            dz = DIZHI[(mz_idx + i) % 12]
        else:
            dg = TIANGAN[(mg_idx - i) % 10]
            dz = DIZHI[(mz_idx - i) % 12]
        
        start_age = qiyun_age + (i - 1) * 10
        end_age = start_age + 9
        dayun_list.append({
            "序号": i,
            "天干": dg,
            "地支": dz,
            "起始岁": start_age,
            "结束岁": end_age,
        })
    
    return qiyun_age, forward, dayun_list


# ═══════════════════════════════════════════════════════════════
# 九、流年流月计算
# ═══════════════════════════════════════════════════════════════

def calc_liunian(target_year):
    """计算某年的流年干支"""
    gan_idx = (target_year - 4) % 10
    zhi_idx = (target_year - 4) % 12
    return TIANGAN[gan_idx], DIZHI[zhi_idx]

def calc_liunian_monthly(target_year):
    """计算某年12个月的流月干支"""
    year_gan, year_zhi = calc_liunian(target_year)
    yg_idx = TIANGAN.index(year_gan)
    
    # 年上起月
    base_table = {0:2, 1:4, 2:6, 3:8, 4:0, 5:2, 6:4, 7:6, 8:8, 9:0}
    base = base_table[yg_idx]
    
    month_zhi_seq = [2,3,4,5,6,7,8,9,10,11,0,1]  # 寅→丑
    month_names = ["正月","二月","三月","四月","五月","六月",
                   "七月","八月","九月","十月","十一月","十二月"]
    jie_names = [
        "立春~惊蛰","惊蛰~清明","清明~立夏","立夏~芒种","芒种~小暑","小暑~立秋",
        "立秋~白露","白露~寒露","寒露~立冬","立冬~大雪","大雪~小寒","小寒~立春"
    ]
    
    jieqi = _get_jieqi_for_year(target_year)
    
    months = []
    for i in range(12):
        mz_idx = month_zhi_seq[i]
        offset = (mz_idx - 2) % 12
        mg_idx = (base + offset) % 10
        
        jm, jd = jieqi[i]
        if i < 11:
            nm, nd = jieqi[i+1]
            jie_range = f"{jm}/{jd}~{nm}/{nd}"
        else:
            next_jieqi = _get_jieqi_for_year(target_year + 1)
            nm, nd = next_jieqi[0]
            jie_range = f"{jm}/{jd}~{nm}/{nd}(次年)"
        
        months.append({
            "序号": i + 1,
            "农历月": month_names[i],
            "天干": TIANGAN[mg_idx],
            "地支": DIZHI[mz_idx],
            "节气区间": jie_range,
            "节名": jie_names[i],
        })
    
    return months

def calc_dayun_yearly(dayun_item, birth_year, ri_gan):
    """
    计算某步大运中每一年的流年信息。
    """
    start_year = birth_year + dayun_item["起始岁"]
    end_year = birth_year + dayun_item["结束岁"]
    
    years = []
    for y in range(start_year, end_year + 1):
        lg, lz = calc_liunian(y)
        age = y - birth_year
        years.append({
            "年份": y,
            "周岁": age,
            "天干": lg,
            "地支": lz,
            "天干十神": shishen(ri_gan, lg),
            "地支藏干": [(c, shishen(ri_gan, c)) for c in CANGGAN[lz]],
            "纳音": nayin(lg, lz),
        })
    return years


# ═══════════════════════════════════════════════════════════════
# 十、主排盘函数
# ═══════════════════════════════════════════════════════════════

def paipan(year, month, day, hour, minute=0, gender='female', birthplace=""):
    """
    主排盘函数。
    
    参数:
        year, month, day: 阳历出生日期
        hour, minute: 出生时间(24小时制)
        gender: 'male' 或 'female'
        birthplace: 出生地(备注用)
    
    返回:
        完整的排盘数据字典
    """
    birth_dt = datetime(year, month, day, hour, minute)
    
    # ── 年柱 ──
    # 判断立春前后
    jieqi = _get_jieqi_for_year(year)
    lichun_m, lichun_d = jieqi[0]
    if month < lichun_m or (month == lichun_m and day < lichun_d):
        nian_year = year - 1
    else:
        nian_year = year
    
    nian_gan_idx = (nian_year - 4) % 10
    nian_zhi_idx = (nian_year - 4) % 12
    nian_gan = TIANGAN[nian_gan_idx]
    nian_zhi = DIZHI[nian_zhi_idx]
    
    # ── 月柱 ──
    yue_gan, yue_zhi = calc_month_pillar(year, month, day, nian_gan)
    
    # ── 日柱 ──
    ri_gan_idx, ri_zhi_idx = day_ganzhi(year, month, day)
    ri_gan = TIANGAN[ri_gan_idx]
    ri_zhi = DIZHI[ri_zhi_idx]
    
    # ── 时柱 ──
    shi_gan, shi_zhi = calc_hour_pillar(ri_gan, hour, minute)
    
    # ── 基础数据组装 ──
    all_gan = [nian_gan, yue_gan, ri_gan, shi_gan]
    all_zhi = [nian_zhi, yue_zhi, ri_zhi, shi_zhi]
    
    pillars = []
    for i, (g, z, name) in enumerate([
        (nian_gan, nian_zhi, "年柱"),
        (yue_gan, yue_zhi, "月柱"),
        (ri_gan, ri_zhi, "日柱"),
        (shi_gan, shi_zhi, "时柱"),
    ]):
        cg = CANGGAN[z]
        pillar = {
            "名称": name,
            "天干": g,
            "地支": z,
            "天干五行": WUXING_GAN[g],
            "天干阴阳": YINYANG_GAN[g],
            "地支五行": WUXING_ZHI[z],
            "天干十神": shishen(ri_gan, g) if g != ri_gan else "日主",
            "纳音": nayin(g, z),
            "藏干": [{"天干": c, "五行": WUXING_GAN[c], "十神": shishen(ri_gan, c)} for c in cg],
            "十二长生": changsheng(ri_gan, z),
        }
        # 年柱月柱时柱才标十神
        if name == "日柱":
            pillar["天干十神"] = "日主"
        pillars.append(pillar)
    
    # ── 神煞 ──
    shensha = calc_shensha(ri_gan, ri_zhi, nian_zhi, all_zhi)
    
    # ── 地支关系 ──
    dizhi_rel = calc_dizhi_relations(all_zhi)
    
    # ── 天干关系 ──
    tiangan_rel = calc_tiangan_relations(all_gan)
    
    # ── 空亡 ──
    kongwang = calc_kongwang(ri_gan, ri_zhi)
    kongwang["命中"] = [z for z in all_zhi if z in kongwang["空亡"]]
    
    # ── 五行统计 ──
    wuxing_count = {"金":0,"木":0,"水":0,"火":0,"土":0}
    for g in all_gan:
        wuxing_count[WUXING_GAN[g]] += 1
    for z in all_zhi:
        wuxing_count[WUXING_ZHI[z]] += 1
    
    canggan_wuxing = {"金":0,"木":0,"水":0,"火":0,"土":0}
    for z in all_zhi:
        for c in CANGGAN[z]:
            canggan_wuxing[WUXING_GAN[c]] += 1
    
    # ── 大运 ──
    qiyun_age, forward, dayun_list = calc_dayun(
        gender, nian_gan, yue_gan, yue_zhi, birth_dt, year
    )
    
    # 为每步大运填充十神等信息
    for dy in dayun_list:
        dy["天干十神"] = shishen(ri_gan, dy["天干"])
        dy["地支藏干"] = [{"天干": c, "五行": WUXING_GAN[c], "十神": shishen(ri_gan, c)} for c in CANGGAN[dy["地支"]]]
        dy["纳音"] = nayin(dy["天干"], dy["地支"])
        dy["十二长生"] = changsheng(ri_gan, dy["地支"])
        # 大运内每年的流年
        dy["流年详情"] = calc_dayun_yearly(dy, year, ri_gan)
    
    # ── 身强身弱初判 ──
    help_body = 0  # 帮身力量
    drain_body = 0  # 克泄耗力量
    ri_wuxing = WUXING_GAN[ri_gan]
    sheng_wo = {"木":"水","火":"木","土":"火","金":"土","水":"金"}
    
    for g in all_gan:
        if g == ri_gan:
            continue
        gw = WUXING_GAN[g]
        if gw == ri_wuxing or gw == sheng_wo[ri_wuxing]:
            help_body += 1
        else:
            drain_body += 1
    for z in all_zhi:
        zw = WUXING_ZHI[z]
        if zw == ri_wuxing or zw == sheng_wo[ri_wuxing]:
            help_body += 1
        else:
            drain_body += 1
    
    # 藏干加权
    for z in all_zhi:
        for c in CANGGAN[z]:
            cw = WUXING_GAN[c]
            if cw == ri_wuxing or cw == sheng_wo[ri_wuxing]:
                help_body += 0.5
            else:
                drain_body += 0.5
    
    strength = "身强" if help_body > drain_body else "身弱" if help_body < drain_body else "中和"
    
    # ── 组装结果 ──
    result = {
        "基本信息": {
            "出生时间": f"{year}年{month}月{day}日 {hour:02d}:{minute:02d}",
            "性别": "女" if gender == 'female' else "男",
            "出生地": birthplace,
        },
        "日主": {
            "天干": ri_gan,
            "五行": WUXING_GAN[ri_gan],
            "阴阳": YINYANG_GAN[ri_gan],
        },
        "四柱": pillars,
        "五行统计": {
            "明字": wuxing_count,
            "藏干": canggan_wuxing,
            "缺失": [wx for wx, cnt in wuxing_count.items() if cnt == 0],
        },
        "身强弱": {
            "判断": strength,
            "帮身力量": round(help_body, 1),
            "克泄耗力量": round(drain_body, 1),
        },
        "神煞": shensha,
        "地支关系": dizhi_rel,
        "天干关系": tiangan_rel,
        "空亡": kongwang,
        "大运": {
            "起运岁": qiyun_age,
            "顺逆": "顺行" if forward else "逆行",
            "列表": dayun_list,
        },
    }
    
    return result


def calc_target_year_detail(bazi_data, target_year):
    """
    计算指定流年的详细信息（含12个月）。
    """
    ri_gan = bazi_data["日主"]["天干"]
    ln_gan, ln_zhi = calc_liunian(target_year)
    months = calc_liunian_monthly(target_year)
    
    # 为每个月补充十神信息
    for m in months:
        m["天干十神"] = shishen(ri_gan, m["天干"])
        m["地支藏干"] = [{"天干": c, "五行": WUXING_GAN[c], "十神": shishen(ri_gan, c)} for c in CANGGAN[m["地支"]]]
    
    birth_year = int(bazi_data["基本信息"]["出生时间"][:4])
    age = target_year - birth_year
    
    # 查当前大运
    current_dayun = None
    for dy in bazi_data["大运"]["列表"]:
        if dy["起始岁"] <= age <= dy["结束岁"]:
            current_dayun = dy
            break
    
    return {
        "年份": target_year,
        "周岁": age,
        "流年天干": ln_gan,
        "流年地支": ln_zhi,
        "流年天干十神": shishen(ri_gan, ln_gan),
        "流年地支藏干": [{"天干": c, "五行": WUXING_GAN[c], "十神": shishen(ri_gan, c)} for c in CANGGAN[ln_zhi]],
        "流年纳音": nayin(ln_gan, ln_zhi),
        "当前大运": current_dayun,
        "流月": months,
    }


# ═══════════════════════════════════════════════════════════════
# 十一、命令行入口
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 6:
        print("用法: python bazi_engine.py <年> <月> <日> <时> <分> [male|female] [出生地] [流年年份]")
        print("示例: python bazi_engine.py 2009 11 3 14 41 female 山东日照 2026")
        sys.exit(1)
    
    y, m, d, h, mi = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    gender = sys.argv[6] if len(sys.argv) > 6 else 'female'
    place = sys.argv[7] if len(sys.argv) > 7 else ""
    target_yr = int(sys.argv[8]) if len(sys.argv) > 8 else None
    
    data = paipan(y, m, d, h, mi, gender, place)
    
    if target_yr:
        liunian = calc_target_year_detail(data, target_yr)
        data["流年详情"] = liunian
    
    print(json.dumps(data, ensure_ascii=False, indent=2))
