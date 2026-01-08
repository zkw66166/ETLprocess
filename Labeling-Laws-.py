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

# ================= 配置：关键词/正则词典（可按需扩展） =================

ORG_PATTERNS = [
    r"财政部\s*、?\s*税务总局",
    r"财政部",
    r"国家税务总局|税务总局",
    r"海关总署",
    r"中国人民银行|人民银行",
    r"市场监管总局",
]

DOC_TYPE_MAP = [
    (r"公告", "部门规范性文件（公告）"),
    (r"通知", "部门规范性文件（通知）"),
    (r"决定|规定|办法|细则|意见", "部门规范性文件（其他）"),
]

DOC_NO_PATTERNS = [
    r"(财税〔\d{4}〕\d+号)",
    r"(财政部\s*税务总局公告\d{4}年第\d+号)",
    r"(财政部公告\d{4}年第\d+号)",
    r"(税务总局公告\d{4}年第\d+号)",
    r"(国发〔\d{4}〕\d+号)",
]

DATE_LABEL_PATTERNS = [
    (r"(成文日期|公布日期|发布|印发)[：: ]?(\d{4}[-年/]\d{1,2}[-月/]\d{1,2})", "publish_date"),
    (r"(自\s*\d{4}[-年/]\d{1,2}[-月/]\d{1,2}\s*起施行|自\s*\d{4}[-年/]\d{1,2}[-月/]\d{1,2}\s*起执行|自\s*\d{4}[-年/]\d{1,2}[-月/]\d{1,2}\s*施行)", "effect_sentence"),
    (r"(自发布之日起施行|自公布之日起施行)", "effect_immediate"),
]

CUTOFF_DATE_PAT = r"\d{4}[-年/]\d{1,2}[-月/]\d{1,2}"

REPEAL_WORDS = ["同时废止", "予以废止", "废止", "失效", "继续免征", "恢复征收", "先征后返"]

TAX_TYPES = ["增值税", "企业所得税", "个人所得税", "印花税", "证券交易印花税", "消费税", "关税"]
TOPICS = ["留抵退税", "免抵退", "即征即退", "先征后返", "优惠政策", "发票管理", "股权转让", "并购重组", "网络货运", "快递服务", "债券利息", "育儿补贴"]
INDUSTRIES = ["制造业", "科学研究和技术服务业", "软件和信息技术服务业", "生态保护和环境治理业", "房地产开发经营"]
REGION_HINTS = ["全国", "省", "自治区", "直辖市", "市", "区", "县", "园区", "经开区", "高新区", "自贸区", "综保区"]

CONDITION_HINTS = ["符合条件", "满足", "同时符合", "具备", "申请前", "连续", "不低于", "超过", "不得", "不超过"]
THRESHOLD_PATTERN = r"(\d+[\.]?\d*)\s*(亿元|万元|元|%|个百分点|个月|个季度|天|年)"
RATIO_PATTERN = r"(比例为|按|按比例|为)\s*(\d+%|\d+\.\d+%|\d+/\d+|\d+\s*%)"
EXCEPTION_HINTS = ["但", "除外", "除.*外", "不包括", "不适用", "另有规定的除外", "已处理的不再调整"]
SCOPE_HINTS = ["适用范围", "适用对象", "纳税人", "快递企业", "承接主体", "房地产开发经营", "一般纳税人", "国债", "地方政府债券", "金融债券", "育儿补贴", "网络货运"]

# ================= 抽取函数（与知识库6+1对齐的增强版） =================

def norm_date(s: str) -> Optional[str]:
    if not s:
        return None
    s = s.replace("年", "-").replace("月", "-").replace("日", "").replace("/", "-")
    try:
        y, m, d = [int(x) for x in s.split("-")]
        return datetime(y, m, d).strftime("%Y-%m-%d")
    except Exception:
        return None

def first_match(patterns: List[str], text: str) -> Optional[str]:
    for p in patterns:
        m = re.search(p, text)
        if m:
            return m.group(1) if m.groups() else m.group(0)
    return None

def extract_title(text: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for i in range(min(6, len(lines))):
        if ("财政部" in lines[i] or "税务总局" in lines[i]) and ("公告" in lines[i] or "通知" in lines[i] or "关于" in lines[i]):
            return lines[i]
    return lines[0] if lines else "未知标题"

def extract_org(text: str) -> str:
    hits = []
    for p in ORG_PATTERNS:
        for m in re.finditer(p, text):
            hits.append(m.group(0))
    hits = list(dict.fromkeys(hits))
    if not hits:
        return "未知（提示：未识别到明确发文机关）"
    if any("财政部" in h for h in hits) and any(("税务总局" in h) for h in hits):
        return "财政部、税务总局"
    return "、".join(hits[:3])

def infer_doc_type(text: str) -> str:
    for p, label in DOC_TYPE_MAP:
        if re.search(p, text):
            return label
    return "未知（提示：未识别到文种，可能为公告/通知）"

def extract_doc_no(text: str) -> str:
    got = first_match(DOC_NO_PATTERNS, text)
    return got or "未知（提示：未识别到文号或文号缺失）"

def extract_dates(text: str) -> Dict[str, Any]:
    publish = None
    effect_immediate = False
    effect_dates = []
    effect_sentences = []
    for pat, tag in DATE_LABEL_PATTERNS:
        for m in re.finditer(pat, text):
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
    extra_dates = re.findall(r"自\s*(" + CUTOFF_DATE_PAT + r")\s*起", text)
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
    status = "现行有效"
    details = []
    abolished_targets = re.findall(r"(公告\d{4}年第\d+号|第\d+号|第[一二三四五六七八九十]+条|国发〔\d{4}〕\d+号)", text)
    for w in REPEAL_WORDS:
        if w in text:
            details.append(w)
    note = ""
    if "同时废止" in text or "予以废止" in text:
        status = "现行有效（同时废止历史文件）"
        if abolished_targets:
            note = "废止历史：{}".format(", ".join(sorted(set(abolished_targets))))
    elif "失效" in text:
        status = "部分失效或存在失效条款（需核实）"
    return {"时效性": status, "废止/过渡提示": "、".join(details) or "无", "废止说明": note or "无"}

def extract_scope(text: str) -> Dict[str, Any]:
    sentences = re.split(r"[。；;]\s*", text)
    hits = [s for s in sentences if any(k in s for k in SCOPE_HINTS)]
    sample = "；".join(hits[:4])
    subject = []
    if "一般纳税人" in text:
        subject.append("增值税一般纳税人")
    if "承接主体" in text:
        subject.append("社保划转承接主体")
    if "快递企业" in text:
        subject.append("快递企业及备案分支/末端网点")
    if "网络货运" in text:
        subject.append("网络货运经营者（承运人身份）")
    if "房地产开发经营" in text:
        subject.append("房地产开发经营业纳税人")
    region = "全国（默认，除非条文另有地域限定）"
    if "省" in text or "自治区" in text or "直辖市" in text:
        region = "全国范围适用（含省/自治区/直辖市，具体地域限制未识别）"
    return {
        "适用范围摘录": sample[:500] + ("..." if len(sample) > 500 else "") if sample else "未知（未识别到明显适用范围语句）",
        "适用主体特征": "、".join(subject) if subject else "未知（需人工补充）",
        "地域适用": region
    }

def extract_upper_lower_relations(text: str) -> Dict[str, Any]:
    refs = re.findall(r"(国发〔\d{4}〕\d+号|公告\d{4}年第\d+号|财政部.*?公告\d{4}年第\d+号|第[一二三四五六七八九十]+条)", text)
    mentions = list(dict.fromkeys(refs))
    relations = []
    if "同时废止" in text or "予以废止" in text:
        for m in mentions:
            relations.append({"type": "废止", "target": m})
    if "根据" in text or "依据" in text:
        relations.append({"type": "依据/上位法引用", "target": "见正文语句"})
    if "恢复征收" in text or "继续免征" in text:
        relations.append({"type": "口径变动", "target": "征免口径调整"})
    return {
        "引用/关系对象": mentions[:30],
        "关系三元组": relations or [{"type": "未知", "target": "未识别到明确关系，需人工补充"}]
    }

def infer_effect_rank(doc_type: str) -> str:
    if "部门规范性文件" in doc_type:
        return "部门规范性文件（低于法律、行政法规、国务院决定，高于部门内部指引）"
    return "未知（无法根据文种推断位阶）"

def tags_from_text(text: str) -> Dict[str, List[str]]:
    tax = [t for t in TAX_TYPES if t in text] or ["待补充"]
    topic = [t for t in TOPICS if t in text] or ["待补充"]
    industry = [i for i in INDUSTRIES if i in text] or ["通用/未特指"]
    region = [r for r in REGION_HINTS if r in text] or ["全国/未特指"]
    level = ["部门规范性（推断）"]
    return {"税种": tax, "专题": topic, "行业": industry, "区域标签": region, "层级标签": level}

def extract_computable_points(text: str) -> Dict[str, Any]:
    sentences = re.split(r"[。；;]\s*", text)
    conditions = [s for s in sentences if any(k in s for k in CONDITION_HINTS)]
    thresholds = re.findall(THRESHOLD_PATTERN, text)
    ratios = re.findall(RATIO_PATTERN, text)
    exceptions = [s for s in sentences if any(re.search(h, s) for h in EXCEPTION_HINTS)]
    return {
        "条件与必要项摘录": "；".join(conditions[:8])[:1000] or "未知",
        "阈值/上限/金额数字": [f"{v}{u}" for v, u in thresholds][:30],
        "比例/分档提示": [f"{a}{b}" for a, b in ratios][:30],
        "例外/排除摘录": "；".join(exceptions[:6])[:600] or "未知"
    }

def segment_into_mecu(text: str) -> List[Dict[str, Any]]:
    lines = [l.rstrip() for l in text.splitlines()]
    segments = []
    buf = []
    def is_header(s: str) -> bool:
        if re.match(r"^\s*第[一二三四五六七八九十百]+[条款项目]", s):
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
    mecus = []
    if not segments and text.strip():
        segments = [text]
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
    if "部门规范性" not in doc["效力位阶"]:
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
    org = extract_org(text)
    doc_type = infer_doc_type(text)
    doc_no = extract_doc_no(text)
    dates = extract_dates(text)
    validity = detect_validity(text)
    scope = extract_scope(text)
    relations = extract_upper_lower_relations(text)
    rank = infer_effect_rank(doc_type)
    tags = tags_from_text(text)
    comp = extract_computable_points(text)
    mecus = segment_into_mecu(text)
    result = {
        "文件名称": title,
        "层级/文种": doc_type,
        "发文机关": org,
        "文号": doc_no,
        "发布日期/施行日期": dates,
        "失效/废止状态": validity,
        "时效性（现行/部分失效/废止）": validity.get("时效性"),
        "适用范围": scope,
        "效力位阶": rank,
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
            "文号": doc_no,
            "适用范围": scope,
            "效力位阶": rank
        })
    }
    return result

# ================= 文件读取与批处理 =================

def read_txt(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        # 尝试常见编码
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
    # 简易兜底：尝试二进制解码；建议生产环境用antiword/libreoffice转换
    try:
        with open(path, "rb") as f:
            data = f.read()
        # 粗暴尝试gbk/utf-8解码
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

    # CSV写核心字段
    fields = ["来源ID","文件名称","层级/文种","发文机关","文号","发布日期","施行日期",
              "生效说明","时效性","废止/过渡提示","废止说明","适用主体特征","地域适用",
              "效力位阶","税种","专题","行业","区域标签"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for idx, item in enumerate(data, start=1):
            row = flatten_core_row(item, src_id=str(idx))
            writer.writerow(row)

    return json_path, csv_path

# ================= 进度显示与主流程 =================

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
    # 选择文件夹
    folder = select_folder_gui()
    if not folder:
        # 退化到命令行输入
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
        text = read_file_as_text(path)
        if not text.strip():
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
            res = analyze_document(text, fallback_title=fn)
            res["来源路径"] = path

        results.append(res)

        elapsed = time.time() - t0
        total_elapsed = time.time() - start
        eta = (total_elapsed / i) * (total - i) if i > 0 else 0
        print_progress("处理进度", i, total, extra=f"[当前: {fn} 用时{elapsed:.2f}s | 预计剩余 {eta:.1f}s]")

    print("\n处理完成，正在写出结果文件...")

    json_path, csv_path = save_results(folder, basename_tag="标识_", data=results)

    print(f"结果已保存：\n- JSON: {json_path}\n- CSV:  {csv_path}")
    print("提示：请对关键信息（发文机关、文号、施行日期、时效性、适用主体）进行人工抽检与确认。")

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
