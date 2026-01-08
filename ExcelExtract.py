import pandas as pd
import re
import numpy as np
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

def clean_item_name(item):
    """清洗项目名称，去除空格、标点符号等"""
    if pd.isna(item) or item is None:
        return ""
    item = str(item)
    # 去除所有空格、冒号、括号等非字母数字字符（保留汉字和数字）
    item = re.sub(r'[\s：:()（）\n、，,]+', '', item)
    # 特殊处理"减：累计折旧"
    if "减累计折旧" in item:
        return "累计折旧"
    # 特殊处理"实收资本（股本）"
    if "实收资本股本" in item:
        return "实收资本"
    return item

def find_keyword_position(df, keyword):
    """在DataFrame中查找关键词位置"""
    for r_idx, row in df.iterrows():
        for c_idx, value in enumerate(row):
            if isinstance(value, str) and keyword in clean_item_name(value):
                return r_idx, c_idx
    return None, None

def extract_raw_data(raw_file):
    """从原始Excel提取数据并返回清洗后的字典"""
    # 读取原始Excel
    raw_df = pd.read_excel(raw_file, sheet_name="资产负债表", header=None)
    
    # 1. 定位关键位置
    # 查找"资产"标题位置
    asset_header_row, asset_header_col = find_keyword_position(raw_df, "资产")
    # 查找"负债和所有者权益"标题位置
    liability_header_row, liability_header_col = find_keyword_position(raw_df, "负债和所有者权益")
    
    if asset_header_row is None or liability_header_row is None:
        raise ValueError("无法在资产负债表中定位关键列")
    
    # 2. 定位金额列
    # 查找"期末余额"和"年初余额"列
    end_balance_col = None
    start_balance_col = None
    
    # 在资产标题下方查找金额列标题
    for c_idx, value in enumerate(raw_df.iloc[asset_header_row + 1]):
        if isinstance(value, str):
            cleaned = clean_item_name(value)
            if "期末余额" in cleaned:
                end_balance_col = c_idx
            elif "年初余额" in cleaned:
                start_balance_col = c_idx
    
    # 3. 定位数据开始行
    data_start_row = asset_header_row + 2  # 假设数据从标题下方第2行开始
    
    # 4. 提取资产部分数据
    asset_data = {}
    current_section = None
    
    for r_idx in range(data_start_row, len(raw_df)):
        # 获取项目名称
        item_name = raw_df.iloc[r_idx, asset_header_col]
        if pd.isna(item_name):
            continue
        
        cleaned_name = clean_item_name(item_name)
        
        # 检查是否为部分标题（如"流动资产："）
        if cleaned_name.endswith("流动") or cleaned_name.endswith("非流动"):
            current_section = cleaned_name
            continue
        
        # 获取金额值
        end_balance = raw_df.iloc[r_idx, end_balance_col] if end_balance_col is not None else None
        start_balance = raw_df.iloc[r_idx, start_balance_col] if start_balance_col is not None else None
        
        # 处理负值字符串
        if isinstance(end_balance, str) and end_balance.startswith("-"):
            end_balance = -float(end_balance[1:])
        if isinstance(start_balance, str) and start_balance.startswith("-"):
            start_balance = -float(start_balance[1:])
        
        # 存储数据（使用原始名称+部分标题作为键）
        full_key = f"{current_section}_{cleaned_name}" if current_section else cleaned_name
        asset_data[full_key] = (end_balance, start_balance)
        
        # 检查是否到达资产部分结束
        if "资产总计" in cleaned_name:
            break
    
    # 5. 提取负债部分数据
    liability_data = {}
    current_section = None
    
    for r_idx in range(data_start_row, len(raw_df)):
        # 获取项目名称
        item_name = raw_df.iloc[r_idx, liability_header_col]
        if pd.isna(item_name):
            continue
        
        cleaned_name = clean_item_name(item_name)
        
        # 检查是否为部分标题（如"流动负债："）
        if cleaned_name.endswith("流动") or cleaned_name.endswith("非流动"):
            current_section = cleaned_name
            continue
        
        # 获取金额值
        end_balance = raw_df.iloc[r_idx, end_balance_col + (liability_header_col - asset_header_col)]
        start_balance = raw_df.iloc[r_idx, start_balance_col + (liability_header_col - asset_header_col)]
        
        # 处理负值字符串
        if isinstance(end_balance, str) and end_balance.startswith("-"):
            end_balance = -float(end_balance[1:])
        if isinstance(start_balance, str) and start_balance.startswith("-"):
            start_balance = -float(start_balance[1:])
        
        # 存储数据
        full_key = f"{current_section}_{cleaned_name}" if current_section else cleaned_name
        liability_data[full_key] = (end_balance, start_balance)
        
        # 检查是否到达负债部分结束
        if "负债和所有者权益总计" in cleaned_name or "负债总计" in cleaned_name:
            break
    
    # 合并数据
    return {**asset_data, **liability_data}

def map_to_template(template_file, data_dict):
    """将数据映射到新模板"""
    # 读取新模板
    wb = load_workbook(template_file)
    ws = wb.active
    
    # 项目映射关系（新模板项目: 原始表对应项目模式）
    mapping = {
        "货币资金": ["货币资金"],
        "交易性金融资产": ["短期投资", "交易性金融资产"],
        "应收账款": ["应收账款"],
        "预付款项": ["预付账款"],
        "其他应收款": ["其他应收款"],
        "存货": ["存货"],
        "流动资产合计": ["流动资产合计"],
        "长期股权投资": ["长期股权投资"],
        "固定资产": ["固定资产原值", "固定资产账面价值"],
        "累计折旧": ["累计折旧"],
        "无形资产": ["无形资产"],
        "累计摊销": ["累计摊销"],
        "非流动资产合计": ["非流动资产合计"],
        "资产总计": ["资产总计"],
        "短期借款": ["短期借款"],
        "应付账款": ["应付账款"],
        "应付职工薪酬": ["应付职工薪酬"],
        "应交税费": ["应交税费"],
        "流动负债合计": ["流动负债合计"],
        "长期借款": ["长期借款"],
        "非流动负债合计": ["非流动负债合计"],
        "负债合计": ["负债合计"],
        "实收资本": ["实收资本", "实收资本股本"],
        "资本公积": ["资本公积"],
        "盈余公积": ["盈余公积"],
        "未分配利润": ["未分配利润"],
        "所有者权益合计": ["所有者权益合计", "所有者权益或股东权益合计"]
    }
    
    # 遍历模板行并填充数据
    current_section = None
    
    for row in ws.iter_rows(min_row=4):  # 从第4行开始是数据行
        item_cell = row[0]  # A列
        if item_cell.value is None:
            continue
            
        # 检查是否为部分标题
        item_value = str(item_cell.value).strip()
        if item_value.endswith(":") or item_value.endswith("："):
            current_section = clean_item_name(item_value)
            continue
            
        clean_item = clean_item_name(item_cell.value)
        
        # 在映射中查找匹配项
        matched = False
        if clean_item in mapping:
            patterns = mapping[clean_item]
            for pattern in patterns:
                # 在当前部分中搜索匹配项
                search_key = f"{current_section}_{pattern}" if current_section else pattern
                
                for data_key in data_dict:
                    if pattern in data_key:
                        end_balance, start_balance = data_dict[data_key]
                        
                        # 填入数据（保留两位小数）
                        if end_balance is not None and not pd.isna(end_balance):
                            row[1].value = round(float(end_balance), 2)
                        if start_balance is not None and not pd.isna(start_balance):
                            row[2].value = round(float(start_balance), 2)
                        
                        matched = True
                        break
                if matched:
                    break
    
    return wb

def main():
    # 文件路径
    raw_file = "资产负债表raw.xlsx"
    template_file = "balance_sheet_new.xlsx"
    output_file = "reformatted_balance_sheet.xlsx"
    
    try:
        # 从原始文件提取数据
        data_dict = extract_raw_data(raw_file)
        
        # 映射到模板
        wb = map_to_template(template_file, data_dict)
        
        # 保存结果
        wb.save(output_file)
        print(f"转换完成！结果已保存至: {output_file}")
        return True
    except Exception as e:
        print(f"处理过程中出错: {str(e)}")
        return False

if __name__ == "__main__":
    main()
