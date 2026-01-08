import os
import re
import json
import csv
import hashlib
import time
from datetime import datetime
from typing import List, Dict, Any, Optional

# 可选依赖：用于docx读取
try:
    from docx import Document
    HAS_DOCX = True
except Exception:
    HAS_DOCX = False

# 可选：GUI选择文件夹
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
    HAS_TK = True
except Exception:
    HAS_TK = False

# ================= 工具与正则配置 =================

TAX_TYPES = ["增值税", "企业所得税", "个人所得税", "印花税", "证券交易印花税", "消费税", "关税", "环境保护税", "城镇土地使用税", "车船税", "社会保险费"]
TOPICS = ["留抵退税", "免抵退", "即征即退", "先征后返", "优惠政策", "发票管理", "股权转让",
          "并购重组", "网络货运", "快递服务", "债券利息", "育儿补贴", "涉税信息报送"]
INDUSTRIES = ["制造业", "科学研究和技术服务业", "软件和信息技术服务业", "生态保护和环境治理业", "房地产开发经营"]
# 规范短语，避免误将“市/区/县”单字当标签
REGION_PHRASE_PAT = r"(全国|北京市|上海市|天津市|重庆市|省|自治区|直辖市|设区的市|人民政府|人民代表大会|自治州|自治县|园区|经开区|高新区|自贸区|综保区)"

CONDITION_HINTS = ["符合条件", "满足", "同时符合", "具备", "申请前", "连续", "不低于", "超过", "不得", "不超过"]
THRESHOLD_PATTERN = r"(\d+[\.]?\d*)\s*(亿元|万元|元|%|个百分点|个月|个季度|天|年)"
RATIO_PATTERN = r"(比例为|按|按比例|为)\s*(\d+%|\d+\.\d+%|\d+/\d+|\d+\s*%)"
EXCEPTION_HINTS = ["但[^，。；]*", "除外", "除.*外", "不包括", "不适用", "另有规定的除外", "已处理的不再调整"]

# 文号识别（加强）
DOC_NO_PATTERNS = [
    r"(财税〔\d{4}〕\d+号)",
    r"(财政部\s*税务总局公告\d{4}年第\d+号)",
    r"(财政部公告\d{4}年第\d+号)",
    r"(税务总局公告\d{4}年第\d+号)",
    r"(国发〔\d{4}〕\d+号)",
    r"(中华人民共和国?国务院令[ 　]*第\d+号)",
    r"(主席令[ 　]*第\d+号)",
    r"([一-龥]{2,12}部令[ 　]*第\d+号)",
    r"([一-龥]{2,12}人民政府令[ 　]*第\d+号)"
]

DATE_LABEL_PATTERNS = [
    (r"(成文日期|公布日期|发布|印发)[：: ]?(\d{4}[-年/]\d{1,2}[-月/]\d{1,2})", "publish_date"),
    (r"(自\s*\d{4}[-年/]\d{1,2}[-月/]\d{1,2}\s*起施行|自\s*\d{4}[-年/]\d{1,2}[-月/]\d{1,2}\s*起执行|自\s*\d{4}[-年/]\d{1,2}[-月/]\d{1,2}\s*施行)", "effect_sentence"),
    (r"(自发布之日起施行|自公布之日起施行)", "effect_immediate"),
]
CUTOFF_DATE_PAT = r"\d{4}[-年/]\d{1,2}[-月/]\d{1,2}"

REPEAL_TRIGGERS = ["同时废止", "予以废止", "决定废止", "废止"]
REVISION_HINT = "修订"

# ================= 通用工具 =================

def normalize_text(text: str) -> str:
    # 规整空白、合并多重换行，便于跨行文号识别
    t = text.replace("\r", "")
    t = re.sub(r"[ \t\u3000]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t

def norm_date(s: str) -> Optional[str]:
    if not s:
        return None
    s = s.replace("年", "-").replace("月", "-").replace("日", "").replace("/", "-")
    try:
        y, m, d = [int(x) for x in s.split("-")]
        return datetime(y, m, d).strftime("%Y-%m-%d")
    except Exception:
        return None

# ================= 读取文件 =================

def read_txt(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        for enc in ["gb18030", "gbk", "utf-16"]:
            try:
                with open(path, "r", encoding=enc, errors="ignore") as f:
                    return f.read()
            except Exception:
                continue
    return ""

def read_docx(path: str) -> str:
    if not HAS_DOCX:
        return ""
    try:
        doc = Document(path)
        return "\n".join([p.text for p in doc.paragraphs])
    except Exception:
        return ""

def read_doc(path: str) -> str:
    try:
        with open(path, "rb") as f:
            data = f.read()
        for enc in ["gb18030", "gbk", "utf-8", "utf-16"]:
            try:
                return data.decode(enc, errors="ignore")
            except Exception:
                continue
    except Exception:
        pass
    return ""

def read_file_as_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        return read_txt(path)
    elif ext == ".docx":
        return read_docx(path)
    elif ext == ".doc":
        return read_doc(path)
    else:
        return ""

def list_documents(folder: str) -> List[str]:
    exts = {".txt", ".docx", ".doc"}
    paths = []
    for root, _, files in os.walk(folder):
        for fn in files:
            if os.path.splitext(fn)[1].lower() in exts:
                paths.append(os.path.join(root, fn))
    return paths

# ================= 抽取核心字段 =================

def extract_title(text: str) -> str:
    t = normalize_text(text)
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    for i in range(min(6, len(lines))):
        if ("公告" in lines[i] or "通知" in lines[i] or "条例" in lines[i] or "办法" in lines[i] or "规定" in lines[i] or "法" in lines[i]) and ("中华" in lines[i] or "国务院" in lines[i] or "税务总局" in lines[i] or "财政部" in lines[i] or "互联网平台" in lines[i]):
            return lines[i]
    return lines[0] if lines else "未知标题"

def extract_doc_no(text: str) -> str:
    t = normalize_text(text)
    for p in DOC_NO_PATTERNS:
        m = re.search(p, t)
        if m:
            return m.group(1)
    return "未知（提示：未识别到文号或文号缺失）"

def infer_org_from_docno(docno: str) -> Optional[str]:
    if not docno or "未知" in docno:
        return None
    if "国务院令" in docno:
        return "国务院"
    if "主席令" in docno:
        return "国家主席（公布）"
    m = re.search(r"([一-龥]{2,12})部令", docno)
    if m:
        return m.group(1)
    m2 = re.search(r"([一-龥]{2,12}人民政府)令", docno)
    if m2:
        return m2.group(1)
    return None

def extract_org(text: str, docno: Optional[str]=None) -> str:
    t = normalize_text(text)
    ORG_PATTERNS = [
        r"财政部\s*、?\s*税务总局",
        r"财政部",
        r"国家税务总局|税务总局",
        r"国务院",
        r"中国人民银行|人民银行",
        r"市场监管总局",
    ]
    hits = []
    for p in ORG_PATTERNS:
        for m in re.finditer(p, t):
            hits.append(m.group(0))
    hits = list(dict.fromkeys(hits))
    if hits:
        if any("财政部" in h for h in hits) and any(("税务总局" in h) for h in hits):
            return "财政部、税务总局"
        if "国务院" in hits:
            return "国务院"
        return "、".join(hits[:2])
    if docno:
        org2 = infer_org_from_docno(docno)
        if org2:
            return org2
    return "未知（提示：未识别到明确发文机关）"

def infer_level_from_docno(docno: str, doc_type_guess: str) -> str:
    if "国务院令" in (docno or ""):
        return "行政法规（国务院令）"
    if "主席令" in (docno or ""):
        return "法律（国家主席公布）"
    if re.search(r"[一-龥]{2,12}部令", docno or ""):
        return "部门规章（部令）"
    if "公告" in (doc_type_guess or ""):
        return "部门规范性文件（公告）"
    if "通知" in (doc_type_guess or ""):
        return "部门规范性文件（通知）"
    return "部门规范性文件（推断）"

def extract_doc_type(text: str) -> str:
    t = normalize_text(text)
    if "公告" in t:
        return "部门规范性文件（公告）"
    if "通知" in t:
        return "部门规范性文件（通知）"
    if "条例" in t:
        return "条例/规章类（需结合文号判定）"
    if "办法" in t:
        return "办法类（需结合文号判定）"
    if "规定" in t:
        return "规定类（需结合文号判定）"
    if "法" in t:
        return "法律/实施条例（需结合文号判定）"
    return "未知（提示：未识别到文种）"

def extract_dates(text: str) -> Dict[str, Any]:
    t = normalize_text(text)
    publish = None
    effect_immediate = False
    effect_dates = []
    effect_sentences = []
    for pat, tag in DATE_LABEL_PATTERNS:
        for m in re.finditer(pat, t):
            if tag == "publish_date" and not publish:
                raw = m.group(2) if m.lastindex and m.lastindex >= 2 else None
                publish = norm_date(raw)
            elif tag == "effect_immediate":
                effect_immediate = True
            elif tag == "effect_sentence":
                effect_sentences.append(m.group(0))
                ds = re.findall(CUTOFF_DATE_PAT, m.group(0))
                for d in ds:
                    nd = norm_date(d)
                    if nd:
                        effect_dates.append(nd)
    extra_dates = re.findall(r"自\s*(" + CUTOFF_DATE_PAT + r")\s*起", t)
    for d in extra_dates:
        nd = norm_date(d)
        if nd:
            effect_dates.append(nd)
    effect_dates = sorted(set(effect_dates))
    result = {
        "发布日期": publish or "未知（提示：未识别到成文/发布日期）",
        "施行日期": None,
        "生效区间": {"start_date": None, "end_date": None},
        "生效说明": None
    }
    if effect_immediate:
        result["施行日期"] = "自发布之日起"
        result["生效区间"]["start_date"] = publish
    elif effect_dates:
        result["施行日期"] = effect_dates[0]
        result["生效区间"]["start_date"] = effect_dates[0]
        if len(effect_dates) > 1:
            result["生效说明"] = f"识别到多个时间点：{', '.join(effect_dates)}（可能含分界/过渡条款，需人工核实）"
    elif effect_sentences:
        result["生效说明"] = "；".join(effect_sentences[:3])
    return result

def detect_validity(text: str) -> Dict[str, Any]:
    t = normalize_text(text)
    status = "现行有效"
    details = []
    if REVISION_HINT in t:
        details.append("修订")
    if "废止" in t:
        details.append("废止（需核实对象）")
    # 仅在附近句抓取“废止对象”
    abolitions = []
    lines = t.split("\n")
    for i, line in enumerate(lines):
        if any(k in line for k in REPEAL_TRIGGERS):
            span = " ".join(lines[max(0, i-1):min(len(lines), i+2)])
            targets = re.findall(r"(公告\d{4}年第\d+号|[一-龥]{2,12}部令第\d+号|国务院令第\d+号|《[^》]+》|[一-龥]{2,20}决定)", span)
            abolitions.extend(targets)
    abolitions = list(dict.fromkeys(abolitions))
    note = "无"
    if abolitions:
        status = "现行有效（同时废止部分历史文件）"
        note = "废止历史：" + ", ".join(abolitions)
    return {"时效性": status, "废止/过渡提示": "、".join(details) or "无", "废止说明": note}

def extract_scope(text: str) -> Dict[str, Any]:
    t = normalize_text(text)
    sentences = re.split(r"[。；;]\s*", t)
    # 适用范围摘录（启发式）
    hints = ["适用范围", "适用对象", "纳税人", "平台", "互联网平台", "从业人员", "企业", "个人", "单位", "人民政府"]
    hits = [s for s in sentences if any(k in s for k in hints)]
    sample = "；".join(hits[:4])

    # 适用主体特征（启发式）
    subject = []
    if "一般纳税人" in t:
        subject.append("增值税一般纳税人")
    if "承接主体" in t:
        subject.append("社保划转承接主体")
    if "快递企业" in t:
        subject.append("快递企业及备案分支/末端网点")
    if "网络货运" in t:
        subject.append("网络货运经营者（承运人身份）")
    if "房地产开发经营" in t:
        subject.append("房地产开发经营业纳税人")
    if "互联网平台" in t:
        subject.append("互联网平台企业及平台内经营者、从业人员")

    # 地域适用（规则化）
    # 行政法规/国务院令 → 默认全国；否则匹配规范短语
    docno = extract_doc_no(text)
    region = []
    if "国务院令" in docno:
        region = ["全国", "省", "自治区", "直辖市", "市", "区", "县"]
    else:
        if re.search(REGION_PHRASE_PAT, t):
            # 出现规范短语，仍按全国优先展示全层级（如无明确限定，默认覆盖全国）
            region = ["全国/未特指"]
        else:
            region = ["全国/未特指"]

    return {
        "适用范围摘录": sample[:500] + ("..." if len(sample) > 500 else "") if sample else "未知（未识别到明显适用范围语句）",
        "适用主体特征": "、".join(subject) if subject else "未知（需人工补充）",
        "地域适用": "、".join(region)
    }

def extract_upper_lower_relations(text: str) -> Dict[str, Any]:
    t = normalize_text(text)
    refs = []
    relations = []
    # 上位法依据
    bases = re.findall(r"(根据|依据|依照)《([^》]+)》", t)
    for _, law in bases:
        if law not in refs:
            refs.append(law)
        relations.append({"type":"依据/上位法引用","target":law})
    # 其他文号/引用
    extra = re.findall(r"(国发〔\d{4}〕\d+号|公告\d{4}年第\d+号|[一-龥]{2,12}部令第\d+号|国务院令第\d+号|《[^》]+》决定)", t)
    for x in extra:
        if x not in refs:
            refs.append(x)
    # 废止对象（就近句）
    lines = t.split("\n")
    abolitions = []
    for i, line in enumerate(lines):
        if any(k in line for k in REPEAL_TRIGGERS):
            span = " ".join(lines[max(0, i-1):min(len(lines), i+2)])
            targets = re.findall(r"(公告\d{4}年第\d+号|[一-龥]{2,12}部令第\d+号|国务院令第\d+号|《[^》]+》)", span)
            for tar in targets:
                abolitions.append(tar)
    abolitions = list(dict.fromkeys(abolitions))
    for t0 in abolitions:
        relations.append({"type":"废止","target":t0})

    if not relations:
        relations = [{"type":"未知","target":"未识别到明确关系，需人工补充"}]
    return {"引用/关系对象": refs[:30], "关系三元组": relations}

def extract_computable_points(text: str) -> Dict[str, Any]:
    t = normalize_text(text)
    sentences = re.split(r"[。；;]\s*", t)
    conditions = [s for s in sentences if any(k in s for k in CONDITION_HINTS)]
    thresholds = re.findall(THRESHOLD_PATTERN, t)
    ratios = re.findall(RATIO_PATTERN, t)
    exceptions = []
    for s in sentences:
        for h in EXCEPTION_HINTS:
            if re.search(h, s):
                exceptions.append(s)
                break
    return {
        "条件与必要项摘录": "；".join(conditions[:8])[:1000] or "未知",
        "阈值/上限/金额数字": [f"{v}{u}" for v, u in thresholds][:30],
        "比例/分档提示": [f"{a}{b}" for a, b in ratios][:30],
        "例外/排除摘录": "；".join(exceptions[:6])[:600] or "未知"
    }

def segment_into_mecu(text: str) -> List[Dict[str, Any]]:
    t = normalize_text(text)
    lines = [l.rstrip() for l in t.splitlines()]
    segments = []
    buf = []
    def is_header(s: str) -> bool:
        if re.match(r"^\s*第[一二三四五六七八九十百]+[条章款项目]", s):
            return True
        if re.match(r"^\s*[（(]?[一二三四五六七八九十]+[）)].*", s):
            return True
        if re.match(r"^\s*\d+[、\.)，].*", s):
            return True
        return False
    for ln in lines:
        if is_header(ln):
            if buf:
                segments.append("\n".join(buf).strip())
                buf = []
        if ln.strip():
            buf.append(ln)
    if buf:
        segments.append("\n".join(buf).strip())
    if not segments and t.strip():
        segments = [t]
    mecus = []
    for i, seg in enumerate(segments):
        h = hashlib.md5(seg.encode("utf-8")).hexdigest()[:12]
        mecus.append({
            "mecu_id": f"MECU_{i+1}_{h}",
            "标题或序号": seg.splitlines()[0][:100],
            "文本": seg[:2500],
            "生效区间": {"start_date": None, "end_date": None},
            "地域适用": "继承文档级（如有差异需人工标注）",
            "证据强度": "强约束/辅助（待人工标注）"
        })
    return mecus

def tags_from_text(text: str, docno: str) -> Dict[str, List[str]]:
    t = normalize_text(text)
    tax = [x for x in TAX_TYPES if x in t] or ["待补充"]
    topic = [x for x in TOPICS if x in t] or ["待补充"]
    industry = [x for x in INDUSTRIES if x in t] or ["通用/未特指"]

    # 区域标签：行政法规默认全国，否则保留“全国/未特指”
    if "国务院令" in (docno or ""):
        region = ["全国", "省", "自治区", "直辖市", "市", "区", "县"]
    else:
        if re.search(REGION_PHRASE_PAT, t):
            region = ["全国/未特指"]
        else:
            region = ["全国/未特指"]

    # 层级标签（粗略）
    level = []
    if "国务院令" in (docno or ""):
        level.append("行政法规")
    elif re.search(r"[一-龥]{2,12}部令", docno or ""):
        level.append("部门规章")
    elif "公告" in t or "通知" in t:
        level.append("部门规范性文件")
    else:
        level.append("部门规范性文件（推断）")

    return {"税种": tax, "专题": topic, "行业": industry, "区域标签": region, "层级标签": level}

def build_quality_flags(doc: Dict[str, Any]) -> Dict[str, Any]:
    issues = []
    if not doc["发布日期/施行日期"]["施行日期"] and not doc["发布日期/施行日期"]["生效说明"]:
        issues.append("未识别施行日期/分界条款")
    if "未知" in doc["发文机关"]:
        issues.append("未识别发文机关")
    if "未知" in doc["文号"]:
        issues.append("未识别文号")
    if "未知" in doc["适用范围"]["适用主体特征"]:
        issues.append("适用主体特征不明确")
    if "行政法规" not in doc.get("效力位阶","") and "部门" not in doc.get("效力位阶",""):
        issues.append("效力位阶待人工确认")
    return {
        "自动校验提示": issues or ["无显著缺项（仍建议人工抽检）"],
        "人工复核状态": "未复核",
        "置信度": "启发式（建议人工确认关键字段）",
        "变更影响清单": []
    }

def analyze_document(text: str, fallback_title: Optional[str]=None) -> Dict[str, Any]:
    title = extract_title(text)
    if fallback_title:
        title = fallback_title
    docno = extract_doc_no(text)
    org = extract_org(text, docno)
    doc_type_guess = extract_doc_type(text)
    level = infer_level_from_docno(docno, doc_type_guess)
    dates = extract_dates(text)
    validity = detect_validity(text)
    scope = extract_scope(text)
    relations = extract_upper_lower_relations(text)
    tags = tags_from_text(text, docno)
    comp = extract_computable_points(text)
    mecus = segment_into_mecu(text)

    result = {
        "文件名称": title,
        "层级/文种": doc_type_guess,
        "发文机关": org,
        "文号": docno,
        "发布日期/施行日期": dates,
        "失效/废止状态": validity,
        "时效性（现行/部分失效/废止）": validity.get("时效性"),
        "适用范围": scope,
        "效力位阶": level,
        "多维标签": tags,
        "上位法/下位法与关系": relations,
        "可计算化要点": comp,
        "法条引用关系（摘录）": relations.get("引用/关系对象", []),
        "片段级证据（MECU）": mecus,
        "证据与引用链占位": {
            "同源文本一致性": "待标注（公报版/网站版）",
            "证据哈希算法": "MD5",
            "外部引用URL": "待填（如有）",
        },
        "备案/审查状态": "待标注（是否依法公开/备案/审查）",
        "版本与时点回放": {
            "生效区间": dates.get("生效区间"),
            "口径时间线提示": validity.get("废止/过渡提示")
        },
        "质量与审计闭环": build_quality_flags({
            "发布日期/施行日期": dates,
            "发文机关": org,
            "文号": docno,
            "适用范围": scope,
            "效力位阶": level
        })
    }
    return result

# ================= 保存与输出 =================

def flatten_core_row(item: Dict[str, Any], src_id: str) -> Dict[str, Any]:
    return {
        "来源ID": src_id,
        "文件名称": item.get("文件名称",""),
        "层级/文种": item.get("层级/文种",""),
        "发文机关": item.get("发文机关",""),
        "文号": item.get("文号",""),
        "发布日期": item["发布日期/施行日期"].get("发布日期"),
        "施行日期": item["发布日期/施行日期"].get("施行日期"),
        "生效说明": item["发布日期/施行日期"].get("生效说明"),
        "时效性": item["失效/废止状态"].get("时效性"),
        "废止/过渡提示": item["失效/废止状态"].get("废止/过渡提示"),
        "废止说明": item["失效/废止状态"].get("废止说明"),
        "适用主体特征": item["适用范围"].get("适用主体特征"),
        "地域适用": item["适用范围"].get("地域适用"),
        "效力位阶": item.get("效力位阶",""),
        "税种": "、".join(item["多维标签"].get("税种",[])),
        "专题": "、".join(item["多维标签"].get("专题",[])),
        "行业": "、".join(item["多维标签"].get("行业",[])),
        "区域标签": "、".join(item["多维标签"].get("区域标签",[])),
    }

def save_results(folder: str, basename_tag: str, data: List[Dict[str, Any]]):
    folder_name = os.path.basename(os.path.abspath(folder))
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"{basename_tag}{folder_name}_{now}"
    json_path = os.path.join(folder, f"{base}.json")
    csv_path = os.path.join(folder, f"{base}.csv")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    fields = ["来源ID","文件名称","层级/文种","发文机关","文号","发布日期","施行日期",
              "生效说明","时效性","废止/过渡提示","废止说明","适用主体特征","地域适用",
              "效力位阶","税种","专题","行业","区域标签"]
    # 使用UTF-8带BOM，Excel直开不乱码
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for idx, item in enumerate(data, start=1):
            row = flatten_core_row(item, src_id=str(idx))
            writer.writerow(row)

    return json_path, csv_path

# ================= 交互与主流程 =================

def select_folder_gui() -> Optional[str]:
    if not HAS_TK:
        return None
    root = tk.Tk()
    root.withdraw()
    folder = filedialog.askdirectory(title="请选择需要批处理的法规文件夹")
    root.update()
    return folder or None

def print_progress(prefix: str, current: int, total: int, bar_len: int = 30, extra: str = ""):
    ratio = 0 if total == 0 else current / total
    filled = int(bar_len * ratio)
    bar = "█" * filled + "-" * (bar_len - filled)
    print(f"\r{prefix} |{bar}| {current}/{total} ({ratio*100:5.1f}%) {extra}", end="", flush=True)

def main():
    folder = select_folder_gui()
    if not folder:
        folder = input("请输入需要批处理的文件夹路径：").strip()
    if not folder or not os.path.isdir(folder):
        print("未选择有效的文件夹，程序结束。")
        return

    print(f"已选择文件夹：{folder}")
    paths = list_documents(folder)
    total = len(paths)
    if total == 0:
        print("该文件夹内未发现可处理的txt/docx/doc文件。")
        return
    print(f"共发现文件：{total} 个")

    results: List[Dict[str, Any]] = []
    start = time.time()

    for i, path in enumerate(paths, start=1):
        t0 = time.time()
        fn = os.path.basename(path)
        text_raw = read_file_as_text(path)
        if not text_raw.strip():
            res = {
                "文件名称": fn,
                "层级/文种": "未知",
                "发文机关": "未知",
                "文号": "未知",
                "发布日期/施行日期": {"发布日期": "未知", "施行日期": "未知", "生效区间": {"start_date": None, "end_date": None}, "生效说明": None},
                "失效/废止状态": {"时效性": "未知", "废止/过渡提示": "未知", "废止说明": "未知"},
                "时效性（现行/部分失效/废止）": "未知",
                "适用范围": {"适用范围摘录":"文件无法读取或为空","适用主体特征":"未知","地域适用":"未知"},
                "效力位阶": "未知",
                "多维标签": {"税种":["待补充"],"专题":["待补充"],"行业":["通用/未特指"],"区域标签":["全国/未特指"],"层级标签":["待补充"]},
                "上位法/下位法与关系": {"引用/关系对象": [], "关系三元组":[{"type":"未知","target":"待人工补充"}]},
                "可计算化要点": {"条件与必要项摘录":"未知","阈值/上限/金额数字":[],"比例/分档提示":[],"例外/排除摘录":"未知"},
                "片段级证据（MECU）": [],
                "证据与引用链占位": {},
                "备案/审查状态": "未知",
                "版本与时点回放": {"生效区间":{"start_date": None, "end_date": None},"口径时间线提示":"未知"},
                "质量与审计闭环": {"自动校验提示":["文件读取失败"],"人工复核状态":"未复核","置信度":"低","变更影响清单":[]},
                "来源路径": path
            }
        else:
            res = analyze_document(text_raw, fallback_title=fn)
            res["来源路径"] = path

        results.append(res)

        elapsed = time.time() - t0
        total_elapsed = time.time() - start
        eta = (total_elapsed / i) * (total - i) if i > 0 else 0
        print_progress("处理进度", i, total, extra=f"[当前: {fn} 用时{elapsed:.2f}s | 预计剩余 {eta:.1f}s]")

    print("\n处理完成，正在写出结果文件...")

    json_path, csv_path = save_results(folder, basename_tag="标识_", data=results)

    print(f"结果已保存：\n- JSON: {json_path}\n- CSV:  {csv_path}")
    print("说明：CSV编码为utf-8-sig，Excel可直接打开；请对发文机关、文号、施行日期、时效性、适用主体等关键信息做人工抽检。")

    if HAS_TK:
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo("完成", f"处理完成！\nJSON: {os.path.basename(json_path)}\nCSV: {os.path.basename(csv_path)}")
            root.update()
        except Exception:
            pass

if __name__ == "__main__":
    main()
