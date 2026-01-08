import os
import sys
import datetime
import re
import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd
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

def safe_convert_to_float(value):
    """安全地将值转换为浮点数，处理各种格式"""
    if pd.isna(value) or value is None or value == "":
        return None
    
    if isinstance(value, (int, float)):
        return float(value)
    
    if isinstance(value, str):
        # 去除空格
        value = value.strip()
        if value == "" or value == "-":
            return None
            
        # 处理带括号的负数表示法 (1,234.56)
        if value.startswith("(") and value.endswith(")"):
            try:
                clean_value = value[1:-1].replace(",", "")
                return -float(clean_value)
            except:
                return None
        
        # 处理带减号的负数
        if value.startswith("-"):
            try:
                clean_value = value[1:].replace(",", "")
                return -float(clean_value)
            except:
                return None
        
        # 处理普通数字（可能带逗号）
        try:
            clean_value = value.replace(",", "")
            return float(clean_value)
        except:
            return None
    
    return None

def is_asset_item(item_name):
    """判断是否为资产类项目"""
    if pd.isna(item_name):
        return False
    
    item_str = str(item_name).strip()
    asset_keywords = [
        "资产", "货币资金", "交易性金融资产", "短期投资", "应收", "预付", "存货", 
        "流动资产", "非流动资产", "长期股权投资", "固定资产", "无形资产", 
        "累计折旧", "累计摊销", "在建工程", "开发支出", "长期待摊费用",
        "应收票据", "应收账款", "预付账款", "其他应收款", "原材料", "在产品", 
        "库存商品", "周转材料", "其他流动资产", "长期债券投资", "生产性生物资产",
        "工程物资", "固定资产清理"
    ]
    
    for keyword in asset_keywords:
        if keyword in item_str:
            return True
    return False

def is_liability_item(item_name):
    """判断是否为负债或所有者权益类项目"""
    if pd.isna(item_name):
        return False
    
    item_str = str(item_name).strip()
    liability_keywords = [
        "负债", "所有者权益", "股东权益", "短期借款", "应付", "预收", "应交税费",
        "流动负债", "非流动负债", "长期借款", "实收资本", "股本", "资本公积",
        "盈余公积", "未分配利润", "应付票据", "应付账款", "预收账款", "应付职工薪酬",
        "应付利息", "应付利润", "其他应付款", "其他流动负债", "长期应付款",
        "递延收益", "其他非流动负债"
    ]
    
    for keyword in liability_keywords:
        if keyword in item_str:
            return True
    return False

def find_asset_column(df):
    """查找资产项目名称所在的列"""
    for col_idx in range(len(df.columns)):
        asset_count = 0
        for row_idx in range(len(df)):
            if is_asset_item(df.iloc[row_idx, col_idx]):
                asset_count += 1
        
        # 如果该列包含足够多的资产项目，认为是资产列
        if asset_count >= 3:
            return col_idx
    return None

def find_liability_column(df):
    """查找负债和所有者权益项目名称所在的列"""
    for col_idx in range(len(df.columns)):
        liability_count = 0
        for row_idx in range(len(df)):
            if is_liability_item(df.iloc[row_idx, col_idx]):
                liability_count += 1
        
        # 如果该列包含足够多的负债项目，认为是负债列
        if liability_count >= 3:
            return col_idx
    return None

def extract_raw_data(raw_file):
    """从原始Excel提取数据并返回清洗后的字典"""
    print(f"开始处理文件: {os.path.basename(raw_file)}")
    
    try:
        if raw_file.endswith('.xls'):
            raw_df = pd.read_excel(raw_file, sheet_name=0, header=None, engine='xlrd')
        else:
            raw_df = pd.read_excel(raw_file, sheet_name=0, header=None)
        print("成功读取资产负债表")
    except Exception as e:
        print(f"读取文件失败: {str(e)}")
        if "xlrd" in str(e).lower():
            raise ValueError(f"无法读取.xls文件: 请安装xlrd库 (pip install xlrd)")
        else:
            raise ValueError(f"无法读取资产负债表: {str(e)}")
    
    # 打印前几行数据用于调试
    print("文件前10行数据:")
    for i, row in raw_df.head(10).iterrows():
        print(f"第{i}行: {list(row)}")
    
    # 1. 查找资产项目名称列
    asset_name_col = find_asset_column(raw_df)
    if asset_name_col is None:
        raise ValueError("无法找到资产项目名称列")
    
    print(f"找到资产项目名称列: {get_column_letter(asset_name_col+1)}")
    
    # 2. 查找负债项目名称列
    liability_name_col = find_liability_column(raw_df)
    if liability_name_col is None:
        raise ValueError("无法找到负债和所有者权益项目名称列")
    
    print(f"找到负债项目名称列: {get_column_letter(liability_name_col+1)}")
    
    # 3. 根据规律确定金额列位置
    # 资产部分：项目名称列 + 1 = 期末余额列，项目名称列 + 2 = 期初余额列
    asset_end_col = asset_name_col + 1
    asset_start_col = asset_name_col + 2
    
    # 负债部分：项目名称列 + 1 = 期末余额列，项目名称列 + 2 = 期初余额列
    liability_end_col = liability_name_col + 1
    liability_start_col = liability_name_col + 2
    
    print(f"资产金额列: 期末={get_column_letter(asset_end_col+1)}, 期初={get_column_letter(asset_start_col+1)}")
    print(f"负债金额列: 期末={get_column_letter(liability_end_col+1)}, 期初={get_column_letter(liability_start_col+1)}")
    
    # 4. 提取资产数据
    asset_data = {}
    asset_items_found = 0
    
    print("\n开始提取资产数据:")
    for r_idx in range(len(raw_df)):
        if asset_name_col >= len(raw_df.columns):
            break
            
        item_name = raw_df.iloc[r_idx, asset_name_col]
        if pd.isna(item_name) or item_name is None:
            continue
        
        item_str = str(item_name).strip()
        if item_str == "":
            continue
        
        # 只处理资产类项目
        if not is_asset_item(item_name):
            continue
            
        print(f"第{r_idx}行资产项目: '{item_str}'")
        
        cleaned_name = clean_item_name(item_name)
        
        # 跳过部分标题行
        if (cleaned_name.endswith("：") or cleaned_name.endswith(":") or 
            cleaned_name in ["流动资产", "非流动资产", "资产"] or
            cleaned_name == "" or
            item_str.startswith("其中：") or item_str.startswith("其中:") or 
            item_str.startswith("减：")):
            print(f"  跳过标题行: {cleaned_name}")
            continue
        
        # 获取金额值
        end_balance = None
        start_balance = None
        
        if asset_end_col < len(raw_df.columns):
            end_balance = safe_convert_to_float(raw_df.iloc[r_idx, asset_end_col])
        
        if asset_start_col < len(raw_df.columns):
            start_balance = safe_convert_to_float(raw_df.iloc[r_idx, asset_start_col])
        
        print(f"  金额: 期末={end_balance}, 期初={start_balance}")
        
        # 存储数据（包括合计项和有数据的项目）
        if (end_balance is not None or start_balance is not None or 
            "合计" in cleaned_name or "总计" in cleaned_name):
            asset_data[cleaned_name] = (end_balance, start_balance)
            asset_items_found += 1
            print(f"  ✓ 资产项目: {cleaned_name} -> 期末: {end_balance}, 期初: {start_balance}")
        else:
            print(f"  ✗ 跳过空数据项: {cleaned_name}")
    
    # 5. 提取负债数据
    liability_data = {}
    liability_items_found = 0
    
    print(f"\n开始提取负债数据:")
    for r_idx in range(len(raw_df)):
        if liability_name_col >= len(raw_df.columns):
            break
            
        item_name = raw_df.iloc[r_idx, liability_name_col]
        if pd.isna(item_name) or item_name is None:
            continue
        
        item_str = str(item_name).strip()
        if item_str == "":
            continue
        
        # 只处理负债或所有者权益类项目
        if not is_liability_item(item_name):
            continue
            
        print(f"第{r_idx}行负债项目: '{item_str}'")
        
        cleaned_name = clean_item_name(item_name)
        
        # 跳过部分标题行
        if (cleaned_name.endswith("：") or cleaned_name.endswith(":") or 
            cleaned_name in ["流动负债", "非流动负债", "所有者权益", "股东权益"] or
            cleaned_name == ""):
            print(f"  跳过标题行: {cleaned_name}")
            continue
        
        # 获取金额值
        end_balance = None
        start_balance = None
        
        if liability_end_col < len(raw_df.columns):
            end_balance = safe_convert_to_float(raw_df.iloc[r_idx, liability_end_col])
        
        if liability_start_col < len(raw_df.columns):
            start_balance = safe_convert_to_float(raw_df.iloc[r_idx, liability_start_col])
        
        print(f"  金额: 期末={end_balance}, 期初={start_balance}")
        
        # 存储数据
        if (end_balance is not None or start_balance is not None or 
            "合计" in cleaned_name or "总计" in cleaned_name):
            liability_data[cleaned_name] = (end_balance, start_balance)
            liability_items_found += 1
            print(f"  ✓ 负债项目: {cleaned_name} -> 期末: {end_balance}, 期初: {start_balance}")
        else:
            print(f"  ✗ 跳过空数据项: {cleaned_name}")
    
    print(f"\n成功提取 {asset_items_found} 个资产项目和 {liability_items_found} 个负债项目")
    
    # 合并数据
    all_data = {**asset_data, **liability_data}
    print("\n提取的所有数据项:")
    for key, value in all_data.items():
        print(f"  {key}: {value}")
    
    return all_data

def map_to_template(template_file, data_dict):
    """将数据映射到新模板"""
    print("开始映射数据到新模板...")
    
    try:
        wb = load_workbook(template_file)
        ws = wb.active
    except Exception as e:
        print(f"加载模板文件失败: {str(e)}")
        raise ValueError(f"无法加载模板文件: {str(e)}")
    
    # 增强的项目映射关系
    mapping = {
        "货币资金": ["货币资金"],
        "交易性金融资产": ["短期投资", "交易性金融资产"],
        "应收账款": ["应收账款"],
        "预付款项": ["预付账款", "预付款项"],
        "其他应收款": ["其他应收款"],
        "存货": ["存货"],
        "流动资产合计": ["流动资产合计"],
        "长期股权投资": ["长期股权投资"],
        "固定资产": ["固定资产原值", "固定资产账面价值", "固定资产"],
        "累计折旧": ["累计折旧", "减累计折旧"],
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
        "实收资本": ["实收资本", "实收资本（股本）", "实收资本股本"],
        "资本公积": ["资本公积"],
        "盈余公积": ["盈余公积"],
        "未分配利润": ["未分配利润"],
        "所有者权益合计": ["所有者权益合计", "所有者权益或股东权益合计", "所有者权益（或股东权益）合计"],
        "负债和所有者权益总计": ["负债和所有者权益总计", "负债和所有者权益（或股东权益）总计"]
    }
    
    # 遍历模板行并填充数据
    items_mapped = 0
    unmatched_items = []
    
    for row_idx, row in enumerate(ws.iter_rows(min_row=4), start=4):
        item_cell = row[0]
        if item_cell.value is None:
            continue
            
        # 跳过部分标题行
        item_value = str(item_cell.value).strip()
        if (item_value.endswith(":") or item_value.endswith("：") or 
            item_value in ["资产", "负债和所有者权益", "流动负债", "非流动负债", "所有者权益", "流动资产：", "非流动资产：", "流动负债：", "非流动负债：", "所有者权益："]):
            continue
            
        clean_item = clean_item_name(item_cell.value)
        matched = False
        
        print(f"尝试匹配模板项目: '{clean_item}'")
        
        # 1. 检查映射关系
        if clean_item in mapping:
            for raw_item_pattern in mapping[clean_item]:
                clean_raw_pattern = clean_item_name(raw_item_pattern)
                if clean_raw_pattern in data_dict:
                    end_balance, start_balance = data_dict[clean_raw_pattern]
                    if end_balance is not None:
                        row[1].value = round(float(end_balance), 2)
                    if start_balance is not None:
                        row[2].value = round(float(start_balance), 2)
                    items_mapped += 1
                    matched = True
                    print(f"  ✓ 映射匹配: '{clean_item}' -> '{clean_raw_pattern}'")
                    break
        
        # 2. 直接匹配
        if not matched:
            for raw_key, values in data_dict.items():
                if raw_key == clean_item:
                    end_balance, start_balance = values
                    if end_balance is not None:
                        row[1].value = round(float(end_balance), 2)
                    if start_balance is not None:
                        row[2].value = round(float(start_balance), 2)
                    items_mapped += 1
                    matched = True
                    print(f"  ✓ 直接匹配: '{clean_item}' -> '{raw_key}'")
                    break
        
        # 3. 部分匹配（关键词匹配）
        if not matched:
            for raw_key, values in data_dict.items():
                # 检查模板项目是否包含在原始项目中，或原始项目是否包含在模板项目中
                if (clean_item in raw_key or raw_key in clean_item) and len(clean_item) > 2:
                    end_balance, start_balance = values
                    if end_balance is not None:
                        row[1].value = round(float(end_balance), 2)
                    if start_balance is not None:
                        row[2].value = round(float(start_balance), 2)
                    items_mapped += 1
                    matched = True
                    print(f"  ✓ 部分匹配: '{clean_item}' -> '{raw_key}'")
                    break
        
        if not matched:
            unmatched_items.append(clean_item)
            print(f"  ✗ 未找到匹配项: {clean_item}")
    
    print(f"\n成功映射 {items_mapped} 个数据项到新模板")
    if unmatched_items:
        print(f"未匹配的项目: {', '.join(unmatched_items)}")
    
    return wb

def main():
    root = tk.Tk()
    root.withdraw()
    
    output_dir = "processed_balance_sheets"
    os.makedirs(output_dir, exist_ok=True)
    
    print("请选择资产负债表文件...")
    raw_file = filedialog.askopenfilename(
        title="选择资产负债表文件",
        filetypes=[("Excel文件", "*.xlsx *.xls"), ("所有文件", "*.*")]
    )
    
    if not raw_file:
        print("未选择文件，操作已取消")
        messagebox.showinfo("操作取消", "未选择文件，操作已取消")
        return
    
    if not (raw_file.endswith('.xlsx') or raw_file.endswith('.xls')):
        messagebox.showerror("错误", "请选择Excel文件(.xlsx或.xls格式)")
        return
    
    print("请选择模板文件...")
    template_file = filedialog.askopenfilename(
        title="选择模板文件",
        filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
    )
    
    if not template_file:
        print("未选择模板文件，操作已取消")
        messagebox.showinfo("操作取消", "未选择模板文件，操作已取消")
        return
    
    try:
        data_dict = extract_raw_data(raw_file)
        
        wb = map_to_template(template_file, data_dict)
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(output_dir, f"balance_sheet_{timestamp}.xlsx")
        
        wb.save(output_file)
        print(f"转换完成！结果已保存至: {output_file}")
        
        # 打开结果文件
        if sys.platform == "win32":
            os.startfile(output_file)
        else:
            os.system(f'open "{output_file}"')
        
        message = f"资产负债表处理成功！\n\n结果已保存至:\n{output_file}"
        messagebox.showinfo("处理成功", message)
        return True
        
    except Exception as e:
        error_msg = str(e)
        if "xlrd" in error_msg.lower():
            error_msg += "\n\n请使用命令安装xlrd: pip install xlrd"
        print(f"处理过程中出错: {error_msg}")
        messagebox.showerror("处理错误", error_msg)
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("资产负债表处理工具")
    print("=" * 50)
    main()
    print("程序结束")
