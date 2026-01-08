import pandas as pd
import numpy as np
from datetime import datetime
import os
from tkinter import filedialog, Tk
import warnings
warnings.filterwarnings('ignore')

def select_file():
    """选择Excel文件"""
    root = Tk()
    root.withdraw()  # 隐藏主窗口
    file_path = filedialog.askopenfilename(
        title="请选择发票数据Excel文件",
        filetypes=[("Excel files", "*.xlsx *.xls")]
    )
    return file_path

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
    
    print("列名识别结果:")
    for standard_name, actual_name in column_mapping.items():
        print(f"  {standard_name} -> {actual_name}")
    
    # 检查必需的列是否都找到了
    required_columns = ['金额', '销方名称', '开票日期', '货物或应税劳务名称_大类', 
                       '发票票种', '发票状态', '发票风险等级']
    missing_columns = []
    for col in required_columns:
        if col not in column_mapping:
            missing_columns.append(col)
    
    if missing_columns:
        print(f"警告：未找到以下必需列: {missing_columns}")
        print("请检查Excel文件的列名是否正确")
    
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

def load_data(file_path):
    """加载数据"""
    try:
        df = pd.read_csv(file_path) if file_path.endswith('.csv') else pd.read_excel(file_path)
        print(f"成功加载数据，共{len(df)}条记录")
        return df
    except Exception as e:
        print(f"加载数据失败: {e}")
        return None

def business_analysis(df, column_mapping):
    """经营情况分析"""
    analysis_results = {}
    
    # 获取需要的列数据
    金额 = get_column_value(df, column_mapping, '金额', 0)
    销方名称 = get_column_value(df, column_mapping, '销方名称', '未知供应商')
    开票日期 = get_column_value(df, column_mapping, '开票日期')
    货物大类 = get_column_value(df, column_mapping, '货物或应税劳务名称_大类', '未分类')
    货物名称 = get_column_value(df, column_mapping, '货物或应税劳务名称', '未知商品')
    数量 = get_column_value(df, column_mapping, '数量', 0)
    
    # 1. 总采购金额
    total_amount = 金额.sum()
    analysis_results['总采购金额'] = total_amount
    print(f"总采购金额: {total_amount:,.2f}")
    
    # 2. 主要采购类别
    main_categories = 货物大类.dropna().unique()
    analysis_results['主要采购类别'] = list(main_categories)
    print(f"主要采购类别: {len(main_categories)}个类别")
    
    # 3. 主要采购类别占比
    temp_df = pd.DataFrame({'大类': 货物大类, '金额': 金额})
    category_stats = temp_df.groupby('大类')['金额'].agg(['sum', 'count']).reset_index()
    category_stats['占比'] = (category_stats['sum'] / total_amount * 100).round(2)
    category_stats = category_stats.sort_values('sum', ascending=False)
    category_stats.columns = ['采购类别', '金额', '发票张数', '占比(%)']
    analysis_results['采购类别占比'] = category_stats
    print("采购类别占比统计完成")
    
    # 4. 供应商集中度 (累计占比80%)
    temp_df = pd.DataFrame({'供应商': 销方名称, '金额': 金额})
    supplier_stats = temp_df.groupby('供应商')['金额'].sum().reset_index()
    supplier_stats = supplier_stats.sort_values('金额', ascending=False)
    supplier_stats['累计金额'] = supplier_stats['金额'].cumsum()
    supplier_stats['累计占比'] = (supplier_stats['累计金额'] / total_amount * 100).round(2)
    supplier_concentration = supplier_stats[supplier_stats['累计占比'] <= 80].copy()
    supplier_concentration.columns = ['供应商名称', '采购金额', '累计金额', '累计占比(%)']
    analysis_results['供应商集中度'] = supplier_concentration
    print(f"供应商集中度: 前{len(supplier_concentration)}家供应商占比80%")
    
    # 5. 时间分布
    开票日期_converted = pd.to_datetime(开票日期, errors='coerce')
    月份 = 开票日期_converted.dt.to_period('M')
    temp_df = pd.DataFrame({'月份': 月份, '金额': 金额})
    monthly_stats = temp_df.groupby('月份')['金额'].agg(['sum', 'count']).reset_index()
    monthly_stats['占比'] = (monthly_stats['sum'] / total_amount * 100).round(2)
    monthly_stats.columns = ['月份', '金额', '发票张数', '占比(%)']
    analysis_results['时间分布'] = monthly_stats
    print("时间分布统计完成")
    
    # 6. 高频采购 (数量排名前5)
    temp_df = pd.DataFrame({'商品名称': 货物名称, '数量': 数量, '金额': 金额})
    high_freq = temp_df.groupby('商品名称').agg({
        '数量': 'sum',
        '金额': 'sum'
    }).reset_index()
    high_freq = high_freq.sort_values('数量', ascending=False).head(5)
    high_freq.columns = ['商品名称', '总数量', '总金额']
    analysis_results['高频采购'] = high_freq
    print("高频采购统计完成")
    
    return analysis_results

def compliance_analysis(df, column_mapping):
    """合规性分析"""
    compliance_results = {}
    
    # 获取需要的列数据
    金额 = get_column_value(df, column_mapping, '金额', 0)
    发票票种 = get_column_value(df, column_mapping, '发票票种', '未知票种')
    特定业务类型 = get_column_value(df, column_mapping, '特定业务类型')
    发票状态 = get_column_value(df, column_mapping, '发票状态', '正常')
    发票风险等级 = get_column_value(df, column_mapping, '发票风险等级', '正常')
    
    # 1. 发票类型与来源
    temp_df = pd.DataFrame({'票种': 发票票种, '金额': 金额})
    invoice_type_stats = temp_df.groupby('票种').agg({
        '金额': ['sum', 'count']
    }).reset_index()
    invoice_type_stats.columns = ['发票票种', '金额', '发票张数']
    compliance_results['发票类型与来源'] = invoice_type_stats
    print("发票类型与来源统计完成")
    
    # 2. 红冲发票统计
    red_mask = 金额 < 0
    red_count = red_mask.sum()
    red_amount = 金额[red_mask].sum()
    red_stats = pd.DataFrame({
        '类型': ['红冲发票'],
        '发票张数': [red_count],
        '金额': [red_amount]
    })
    compliance_results['红冲发票统计'] = red_stats
    print(f"红冲发票: {red_count}张，金额: {red_amount:,.2f}")
    
    # 3. 特定业务类型发票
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
    print("特定业务类型发票统计完成")
    
    # 4. 异常发票
    abnormal_mask = 发票状态 == '异常'
    abnormal_count = abnormal_mask.sum()
    abnormal_amount = 金额[abnormal_mask].sum()
    abnormal_stats = pd.DataFrame({
        '状态': ['异常发票'],
        '发票张数': [abnormal_count],
        '金额': [abnormal_amount]
    })
    compliance_results['异常发票'] = abnormal_stats
    print(f"异常发票: {abnormal_count}张，金额: {abnormal_amount:,.2f}")
    
    # 5. 风险发票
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
    print("风险发票统计完成")
    
    return compliance_results

def save_results(business_results, compliance_results, original_filename):
    """保存分析结果到Excel文件"""
    # 生成新文件名
    current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = os.path.splitext(os.path.basename(original_filename))[0]
    output_filename = f"{base_name}_分析结果_{current_time}.xlsx"
    
    with pd.ExcelWriter(output_filename, engine='openpyxl') as writer:
        
        # 经营情况分析结果
        # 总采购金额
        total_df = pd.DataFrame({
            '指标': ['总采购金额'],
            '金额': [business_results['总采购金额']]
        })
        total_df.to_excel(writer, sheet_name='总采购金额', index=False)
        
        # 主要采购类别
        categories_df = pd.DataFrame({
            '序号': range(1, len(business_results['主要采购类别']) + 1),
            '采购类别': business_results['主要采购类别']
        })
        categories_df.to_excel(writer, sheet_name='主要采购类别', index=False)
        
        # 采购类别占比
        business_results['采购类别占比'].to_excel(writer, sheet_name='采购类别占比', index=False)
        
        # 供应商集中度
        business_results['供应商集中度'].to_excel(writer, sheet_name='供应商集中度', index=False)
        
        # 时间分布
        business_results['时间分布'].to_excel(writer, sheet_name='时间分布', index=False)
        
        # 高频采购
        business_results['高频采购'].to_excel(writer, sheet_name='高频采购', index=False)
        
        # 合规性分析结果
        # 发票类型与来源
        compliance_results['发票类型与来源'].to_excel(writer, sheet_name='发票类型与来源', index=False)
        
        # 红冲发票统计
        compliance_results['红冲发票统计'].to_excel(writer, sheet_name='红冲发票统计', index=False)
        
        # 特定业务类型发票
        compliance_results['特定业务类型发票'].to_excel(writer, sheet_name='特定业务类型发票', index=False)
        
        # 异常发票
        compliance_results['异常发票'].to_excel(writer, sheet_name='异常发票', index=False)
        
        # 风险发票
        compliance_results['风险发票'].to_excel(writer, sheet_name='风险发票', index=False)
    
    print(f"分析结果已保存至: {output_filename}")
    return output_filename

def print_summary(business_results, compliance_results):
    """打印分析摘要"""
    print("\n" + "="*50)
    print("发票数据分析摘要")
    print("="*50)
    
    print(f"总采购金额: {business_results['总采购金额']:,.2f} 元")
    print(f"主要采购类别数量: {len(business_results['主要采购类别'])} 个")
    print(f"主要供应商数量(80%集中度): {len(business_results['供应商集中度'])} 家")
    
    # 红冲发票信息
    red_info = compliance_results['红冲发票统计'].iloc[0]
    print(f"红冲发票: {red_info['发票张数']} 张，金额: {red_info['金额']:,.2f} 元")
    
    # 异常发票信息
    abnormal_info = compliance_results['异常发票'].iloc[0]
    print(f"异常发票: {abnormal_info['发票张数']} 张，金额: {abnormal_info['金额']:,.2f} 元")
    
    print("="*50)

def main():
    """主函数"""
    print("发票数据分析系统")
    print("-" * 30)
    
    # 选择文件
    file_path = select_file()
    if not file_path:
        print("未选择文件，程序退出")
        return
    
    print(f"选择的文件: {os.path.basename(file_path)}")
    
    # 加载数据
    df = load_data(file_path)
    if df is None:
        return
    
    # 智能识别列名
    print("\n正在识别列名...")
    column_mapping = identify_columns(df)
    
    print("\n开始进行经营情况分析...")
    business_results = business_analysis(df, column_mapping)
    
    print("\n开始进行合规性分析...")
    compliance_results = compliance_analysis(df, column_mapping)
    
    print("\n保存分析结果...")
    output_file = save_results(business_results, compliance_results, file_path)
    
    print_summary(business_results, compliance_results)
    
    print(f"\n分析完成！结果已保存至: {output_file}")

if __name__ == "__main__":
    main()
