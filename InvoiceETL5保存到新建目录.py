import pandas as pd
import numpy as np
from datetime import datetime
import os
from tkinter import filedialog, Tk
import warnings
import glob
warnings.filterwarnings('ignore')

def select_folder():
    """选择文件夹"""
    root = Tk()
    root.withdraw()  # 隐藏主窗口
    folder_path = filedialog.askdirectory(
        title="请选择包含发票数据Excel文件的文件夹"
    )
    return folder_path

def create_output_folder(source_folder):
    """创建输出文件夹"""
    # 获取源文件夹的父目录和文件夹名
    parent_dir = os.path.dirname(source_folder)
    folder_name = os.path.basename(source_folder)
    
    # 生成新文件夹名：源文件夹名 + 日期时间
    current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_folder_name = f"{folder_name}_分析结果_{current_time}"
    output_folder_path = os.path.join(parent_dir, output_folder_name)
    
    # 创建文件夹
    try:
        os.makedirs(output_folder_path, exist_ok=True)
        print(f"创建输出文件夹: {output_folder_path}")
        return output_folder_path
    except Exception as e:
        print(f"创建输出文件夹失败: {e}")
        return None

def get_excel_files(folder_path):
    """获取文件夹中所有Excel文件"""
    excel_extensions = ['*.xlsx', '*.xls']
    excel_files = []
    
    for extension in excel_extensions:
        pattern = os.path.join(folder_path, extension)
        excel_files.extend(glob.glob(pattern))
    
    return excel_files

def identify_columns(df):
    """智能识别列名"""
    column_mapping = {}
    
    # 定义列名关键词映射
    column_keywords = {
        '序号': ['序号', '编号', 'NO', 'No', 'no'],
        '发票代码': ['发票代码', '代码'],
        '发票号码': ['发票号码', '号码'],
        '数电票号码': ['数电票号码', '电子发票号码'],
        '销方识别号': ['销方识别号', '销售方识别号', '销方税号'],
        '销方名称': ['销方名称', '销售方名称', '开票方名称', '供应商名称'],
        '购方识别号': ['购方识别号', '购买方识别号', '购方税号'],
        '购买方名称': ['购买方名称', '购方名称'],
        '开票日期': ['开票日期', '发票日期', '日期'],
        '税收分类编码': ['税收分类编码', '分类编码'],
        '特定业务类型': ['特定业务类型', '业务类型'],
        '货物或应税劳务名称': ['货物或应税劳务名称', '商品名称', '劳务名称', '货物名称'],
        '货物或应税劳务名称_大类': ['货物或应税劳务名称_大类', '货物或应税劳务名称大类', '商品大类', '大类'],
        '规格型号': ['规格型号', '型号', '规格'],
        '单位': ['单位', '计量单位'],
        '数量': ['数量', '数量'],
        '单价': ['单价', '价格'],
        '金额': ['金额', '不含税金额', '价款'],
        '税率': ['税率', '税率%'],
        '税额': ['税额', '税金'],
        '价税合计': ['价税合计', '含税金额', '总金额'],
        '发票来源': ['发票来源', '来源'],
        '发票票种': ['发票票种', '票种', '发票类型'],
        '发票状态': ['发票状态', '状态'],
        '是否正数发票': ['是否正数发票', '正数发票'],
        '发票风险等级': ['发票风险等级', '风险等级', '风险级别'],
        '开票人': ['开票人', '开票员'],
        '备注': ['备注', '说明', '备注说明']
    }
    
    # 获取数据框的列名
    df_columns = df.columns.tolist()
    
    # 智能匹配列名
    for standard_name, keywords in column_keywords.items():
        found = False
        for keyword in keywords:
            for col in df_columns:
                if keyword in str(col):
                    column_mapping[standard_name] = col
                    found = True
                    break
            if found:
                break
    
    return column_mapping

def get_column_value(df, column_mapping, standard_name, default_value=None):
    """安全获取列值"""
    if standard_name in column_mapping:
        actual_column = column_mapping[standard_name]
        if actual_column in df.columns:
            return df[actual_column]
    
    # 如果找不到列，返回默认值
    if default_value is not None:
        return pd.Series([default_value] * len(df))
    else:
        return pd.Series([np.nan] * len(df))

def check_column_exists(column_mapping, standard_name):
    """检查列是否存在"""
    return standard_name in column_mapping

def load_data(file_path):
    """加载数据"""
    try:
        df = pd.read_excel(file_path)
        return df
    except Exception as e:
        print(f"  加载数据失败: {e}")
        return None

def business_analysis(df, column_mapping, missing_columns):
    """经营情况分析"""
    analysis_results = {}
    
    # 1. 总采购金额
    if check_column_exists(column_mapping, '金额'):
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        analysis_results['总采购金额'] = total_amount
    else:
        missing_columns.append(('总采购金额', '金额'))
        analysis_results['总采购金额'] = 0
    
    # 2. 主要采购类别
    if check_column_exists(column_mapping, '货物或应税劳务名称_大类'):
        货物大类 = get_column_value(df, column_mapping, '货物或应税劳务名称_大类', '未分类')
        main_categories = 货物大类.dropna().unique()
        analysis_results['主要采购类别'] = list(main_categories)
    else:
        missing_columns.append(('主要采购类别', '货物或应税劳务名称_大类'))
        analysis_results['主要采购类别'] = []
    
    # 3. 主要采购类别占比
    if check_column_exists(column_mapping, '货物或应税劳务名称_大类') and check_column_exists(column_mapping, '金额'):
        货物大类 = get_column_value(df, column_mapping, '货物或应税劳务名称_大类', '未分类')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        temp_df = pd.DataFrame({'大类': 货物大类, '金额': 金额})
        category_stats = temp_df.groupby('大类')['金额'].agg(['sum', 'count']).reset_index()
        category_stats['占比'] = (category_stats['sum'] / total_amount * 100).round(2)
        category_stats = category_stats.sort_values('sum', ascending=False)
        category_stats.columns = ['采购类别', '金额', '发票张数', '占比(%)']
        analysis_results['采购类别占比'] = category_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '货物或应税劳务名称_大类'):
            missing_cols.append('货物或应税劳务名称_大类')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('采购类别占比', ','.join(missing_cols)))
        analysis_results['采购类别占比'] = pd.DataFrame(columns=['采购类别', '金额', '发票张数', '占比(%)'])
    
    # 4. 供应商集中度
    if check_column_exists(column_mapping, '销方名称') and check_column_exists(column_mapping, '金额'):
        销方名称 = get_column_value(df, column_mapping, '销方名称', '未知供应商')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        temp_df = pd.DataFrame({'供应商': 销方名称, '金额': 金额})
        supplier_stats = temp_df.groupby('供应商')['金额'].sum().reset_index()
        supplier_stats = supplier_stats.sort_values('金额', ascending=False)
        supplier_stats['累计金额'] = supplier_stats['金额'].cumsum()
        supplier_stats['累计占比'] = (supplier_stats['累计金额'] / total_amount * 100).round(2)
        supplier_concentration = supplier_stats[supplier_stats['累计占比'] <= 80].copy()
        supplier_concentration.columns = ['供应商名称', '采购金额', '累计金额', '累计占比(%)']
        analysis_results['供应商集中度'] = supplier_concentration
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '销方名称'):
            missing_cols.append('销方名称')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('供应商集中度', ','.join(missing_cols)))
        analysis_results['供应商集中度'] = pd.DataFrame(columns=['供应商名称', '采购金额', '累计金额', '累计占比(%)'])
    
    # 5. 时间分布
    if check_column_exists(column_mapping, '开票日期') and check_column_exists(column_mapping, '金额'):
        开票日期 = get_column_value(df, column_mapping, '开票日期')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        开票日期_converted = pd.to_datetime(开票日期, errors='coerce')
        月份 = 开票日期_converted.dt.to_period('M')
        temp_df = pd.DataFrame({'月份': 月份, '金额': 金额})
        monthly_stats = temp_df.groupby('月份')['金额'].agg(['sum', 'count']).reset_index()
        monthly_stats['占比'] = (monthly_stats['sum'] / total_amount * 100).round(2)
        monthly_stats.columns = ['月份', '金额', '发票张数', '占比(%)']
        analysis_results['时间分布'] = monthly_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '开票日期'):
            missing_cols.append('开票日期')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('时间分布', ','.join(missing_cols)))
        analysis_results['时间分布'] = pd.DataFrame(columns=['月份', '金额', '发票张数', '占比(%)'])
    
    # 6. 高频采购
    if (check_column_exists(column_mapping, '货物或应税劳务名称') and 
        check_column_exists(column_mapping, '数量') and 
        check_column_exists(column_mapping, '金额')):
        货物名称 = get_column_value(df, column_mapping, '货物或应税劳务名称', '未知商品')
        数量 = get_column_value(df, column_mapping, '数量', 0)
        金额 = get_column_value(df, column_mapping, '金额', 0)
        temp_df = pd.DataFrame({'商品名称': 货物名称, '数量': 数量, '金额': 金额})
        high_freq = temp_df.groupby('商品名称').agg({
            '数量': 'sum',
            '金额': 'sum'
        }).reset_index()
        high_freq = high_freq.sort_values('数量', ascending=False).head(5)
        high_freq.columns = ['商品名称', '总数量', '总金额']
        analysis_results['高频采购'] = high_freq
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '货物或应税劳务名称'):
            missing_cols.append('货物或应税劳务名称')
        if not check_column_exists(column_mapping, '数量'):
            missing_cols.append('数量')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('高频采购', ','.join(missing_cols)))
        analysis_results['高频采购'] = pd.DataFrame(columns=['商品名称', '总数量', '总金额'])
    
    return analysis_results

def compliance_analysis(df, column_mapping, missing_columns):
    """合规性分析"""
    compliance_results = {}
    
    # 1. 发票类型与来源
    if check_column_exists(column_mapping, '发票票种') and check_column_exists(column_mapping, '金额'):
        发票票种 = get_column_value(df, column_mapping, '发票票种', '未知票种')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        temp_df = pd.DataFrame({'票种': 发票票种, '金额': 金额})
        invoice_type_stats = temp_df.groupby('票种').agg({
            '金额': ['sum', 'count']
        }).reset_index()
        invoice_type_stats.columns = ['发票票种', '金额', '发票张数']
        compliance_results['发票类型与来源'] = invoice_type_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '发票票种'):
            missing_cols.append('发票票种')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('发票类型与来源', ','.join(missing_cols)))
        compliance_results['发票类型与来源'] = pd.DataFrame(columns=['发票票种', '金额', '发票张数'])
    
    # 2. 红冲发票统计
    if check_column_exists(column_mapping, '金额'):
        金额 = get_column_value(df, column_mapping, '金额', 0)
        red_mask = 金额 < 0
        red_count = red_mask.sum()
        red_amount = 金额[red_mask].sum()
        red_stats = pd.DataFrame({
            '类型': ['红冲发票'],
            '发票张数': [red_count],
            '金额': [red_amount]
        })
        compliance_results['红冲发票统计'] = red_stats
    else:
        missing_columns.append(('红冲发票统计', '金额'))
        compliance_results['红冲发票统计'] = pd.DataFrame(columns=['类型', '发票张数', '金额'])
    
    # 3. 特定业务类型发票
    if check_column_exists(column_mapping, '特定业务类型') and check_column_exists(column_mapping, '金额'):
        特定业务类型 = get_column_value(df, column_mapping, '特定业务类型')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        special_mask = 特定业务类型.notna()
        if special_mask.any():
            temp_df = pd.DataFrame({'业务类型': 特定业务类型[special_mask], '金额': 金额[special_mask]})
            special_stats = temp_df.groupby('业务类型').agg({
                '金额': ['sum', 'count']
            }).reset_index()
            special_stats.columns = ['特定业务类型', '金额', '发票张数']
        else:
            special_stats = pd.DataFrame(columns=['特定业务类型', '金额', '发票张数'])
        compliance_results['特定业务类型发票'] = special_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '特定业务类型'):
            missing_cols.append('特定业务类型')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('特定业务类型发票', ','.join(missing_cols)))
        compliance_results['特定业务类型发票'] = pd.DataFrame(columns=['特定业务类型', '金额', '发票张数'])
    
    # 4. 异常发票
    if check_column_exists(column_mapping, '发票状态') and check_column_exists(column_mapping, '金额'):
        发票状态 = get_column_value(df, column_mapping, '发票状态', '正常')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        abnormal_mask = 发票状态 == '异常'
        abnormal_count = abnormal_mask.sum()
        abnormal_amount = 金额[abnormal_mask].sum()
        abnormal_stats = pd.DataFrame({
            '状态': ['异常发票'],
            '发票张数': [abnormal_count],
            '金额': [abnormal_amount]
        })
        compliance_results['异常发票'] = abnormal_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '发票状态'):
            missing_cols.append('发票状态')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('异常发票', ','.join(missing_cols)))
        compliance_results['异常发票'] = pd.DataFrame(columns=['状态', '发票张数', '金额'])
    
    # 5. 风险发票
    if check_column_exists(column_mapping, '发票风险等级') and check_column_exists(column_mapping, '金额'):
        发票风险等级 = get_column_value(df, column_mapping, '发票风险等级', '正常')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        risk_mask = 发票风险等级 != '正常'
        if risk_mask.any():
            temp_df = pd.DataFrame({'风险等级': 发票风险等级[risk_mask], '金额': 金额[risk_mask]})
            risk_stats = temp_df.groupby('风险等级').agg({
                '金额': ['sum', 'count']
            }).reset_index()
            risk_stats.columns = ['风险等级', '金额', '发票张数']
        else:
            risk_stats = pd.DataFrame(columns=['风险等级', '金额', '发票张数'])
        compliance_results['风险发票'] = risk_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '发票风险等级'):
            missing_cols.append('发票风险等级')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('风险发票', ','.join(missing_cols)))
        compliance_results['风险发票'] = pd.DataFrame(columns=['风险等级', '金额', '发票张数'])
    
    return compliance_results

def save_results(business_results, compliance_results, original_filename, missing_columns, output_folder):
    """保存分析结果到Excel文件"""
    # 生成新文件名，保存到输出文件夹
    current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = os.path.splitext(os.path.basename(original_filename))[0]
    output_filename = os.path.join(output_folder, f"{base_name}_分析结果_{current_time}.xlsx")
    
    with pd.ExcelWriter(output_filename, engine='openpyxl') as writer:
        
        # 创建缺失列信息字典
        missing_info = {}
        for analysis_name, missing_cols in missing_columns:
            missing_info[analysis_name] = f"源文件缺少列[{missing_cols}]无法统计{analysis_name}数据"
        
        # 经营情况分析结果
        # 总采购金额
        if '总采购金额' in missing_info:
            total_df = pd.DataFrame({
                'A1': [missing_info['总采购金额']]
            })
        else:
            total_df = pd.DataFrame({
                '指标': ['总采购金额'],
                '金额': [business_results['总采购金额']]
            })
        total_df.to_excel(writer, sheet_name='总采购金额', index=False)
        
        # 主要采购类别
        if '主要采购类别' in missing_info:
            categories_df = pd.DataFrame({
                'A1': [missing_info['主要采购类别']]
            })
        else:
            categories_df = pd.DataFrame({
                '序号': range(1, len(business_results['主要采购类别']) + 1),
                '采购类别': business_results['主要采购类别']
            })
        categories_df.to_excel(writer, sheet_name='主要采购类别', index=False)
        
        # 采购类别占比
        if '采购类别占比' in missing_info:
            category_ratio_df = pd.DataFrame({
                'A1': [missing_info['采购类别占比']]
            })
            category_ratio_df.to_excel(writer, sheet_name='采购类别占比', index=False)
        else:
            business_results['采购类别占比'].to_excel(writer, sheet_name='采购类别占比', index=False)
        
        # 供应商集中度
        if '供应商集中度' in missing_info:
            supplier_df = pd.DataFrame({
                'A1': [missing_info['供应商集中度']]
            })
            supplier_df.to_excel(writer, sheet_name='供应商集中度', index=False)
        else:
            business_results['供应商集中度'].to_excel(writer, sheet_name='供应商集中度', index=False)
        
        # 时间分布
        if '时间分布' in missing_info:
            time_df = pd.DataFrame({
                'A1': [missing_info['时间分布']]
            })
            time_df.to_excel(writer, sheet_name='时间分布', index=False)
        else:
            business_results['时间分布'].to_excel(writer, sheet_name='时间分布', index=False)
        
        # 高频采购
        if '高频采购' in missing_info:
            freq_df = pd.DataFrame({
                'A1': [missing_info['高频采购']]
            })
            freq_df.to_excel(writer, sheet_name='高频采购', index=False)
        else:
            business_results['高频采购'].to_excel(writer, sheet_name='高频采购', index=False)
        
        # 合规性分析结果
        # 发票类型与来源
        if '发票类型与来源' in missing_info:
            invoice_type_df = pd.DataFrame({
                'A1': [missing_info['发票类型与来源']]
            })
            invoice_type_df.to_excel(writer, sheet_name='发票类型与来源', index=False)
        else:
            compliance_results['发票类型与来源'].to_excel(writer, sheet_name='发票类型与来源', index=False)
        
        # 红冲发票统计
        if '红冲发票统计' in missing_info:
            red_df = pd.DataFrame({
                'A1': [missing_info['红冲发票统计']]
            })
            red_df.to_excel(writer, sheet_name='红冲发票统计', index=False)
        else:
            compliance_results['红冲发票统计'].to_excel(writer, sheet_name='红冲发票统计', index=False)
        
        # 特定业务类型发票
        if '特定业务类型发票' in missing_info:
            special_df = pd.DataFrame({
                'A1': [missing_info['特定业务类型发票']]
            })
            special_df.to_excel(writer, sheet_name='特定业务类型发票', index=False)
        else:
            compliance_results['特定业务类型发票'].to_excel(writer, sheet_name='特定业务类型发票', index=False)
        
        # 异常发票
        if '异常发票' in missing_info:
            abnormal_df = pd.DataFrame({
                'A1': [missing_info['异常发票']]
            })
            abnormal_df.to_excel(writer, sheet_name='异常发票', index=False)
        else:
            compliance_results['异常发票'].to_excel(writer, sheet_name='异常发票', index=False)
        
        # 风险发票
        if '风险发票' in missing_info:
            risk_df = pd.DataFrame({
                'A1': [missing_info['风险发票']]
            })
            risk_df.to_excel(writer, sheet_name='风险发票', index=False)
        else:
            compliance_results['风险发票'].to_excel(writer, sheet_name='风险发票', index=False)
    
    return output_filename

def process_single_file(file_path, output_folder):
    """处理单个文件"""
    try:
        # 加载数据
        df = load_data(file_path)
        if df is None:
            return False, "加载数据失败"
        
        # 智能识别列名
        column_mapping = identify_columns(df)
        
        # 记录缺失的列
        missing_columns = []
        
        # 进行分析
        business_results = business_analysis(df, column_mapping, missing_columns)
        compliance_results = compliance_analysis(df, column_mapping, missing_columns)
        
        # 保存结果
        output_file = save_results(business_results, compliance_results, file_path, missing_columns, output_folder)
        
        return True, output_file
        
    except Exception as e:
        return False, str(e)

def print_batch_summary(total_files, success_count, failed_files, output_folder):
    """打印批量处理摘要"""
    print("\n" + "="*60)
    print("批量处理完成统计")
    print("="*60)
    print(f"总文件数: {total_files}")
    print(f"成功处理: {success_count}")
    print(f"处理失败: {len(failed_files)}")
    print(f"成功率: {(success_count/total_files*100):.1f}%")
    print(f"结果保存在: {output_folder}")
    
    if failed_files:
        print("\n失败文件列表:")
        for i, (file_path, error) in enumerate(failed_files, 1):
            print(f"  {i}. {os.path.basename(file_path)}")
            print(f"     错误: {error}")
    
    print("="*60)

def main():
    """主函数"""
    print("发票数据批量分析系统")
    print("-" * 30)
    
    # 选择文件夹
    source_folder = select_folder()
    if not source_folder:
        print("未选择文件夹，程序退出")
        return
    
    print(f"选择的文件夹: {source_folder}")
    
    # 创建输出文件夹
    output_folder = create_output_folder(source_folder)
    if not output_folder:
        print("创建输出文件夹失败，程序退出")
        return
    
    # 获取所有Excel文件
    excel_files = get_excel_files(source_folder)
    
    if not excel_files:
        print("在选择的文件夹中未找到Excel文件")
        return
    
    print(f"找到 {len(excel_files)} 个Excel文件")
    
    # 批量处理文件
    success_count = 0
    failed_files = []
    
    for i, file_path in enumerate(excel_files, 1):
        print(f"\n正在处理第 {i}/{len(excel_files)} 个文件: {os.path.basename(file_path)}")
        
        success, result = process_single_file(file_path, output_folder)
        
        if success:
            success_count += 1
            print(f"  ✓ 处理成功，结果保存至: {os.path.basename(result)}")
        else:
            failed_files.append((file_path, result))
            print(f"  ✗ 处理失败: {result}")
    
    # 打印总结
    print_batch_summary(len(excel_files), success_count, failed_files, output_folder)
    
    print(f"\n批量分析完成！")

if __name__ == "__main__":
    main()
