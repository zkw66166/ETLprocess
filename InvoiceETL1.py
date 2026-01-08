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

def load_data(file_path):
    """加载数据"""
    try:
        df = pd.read_csv(file_path) if file_path.endswith('.csv') else pd.read_excel(file_path)
        print(f"成功加载数据，共{len(df)}条记录")
        return df
    except Exception as e:
        print(f"加载数据失败: {e}")
        return None

def business_analysis(df):
    """经营情况分析"""
    analysis_results = {}
    
    # 1. 总采购金额
    total_amount = df['金额'].sum()
    analysis_results['总采购金额'] = total_amount
    print(f"总采购金额: {total_amount:,.2f}")
    
    # 2. 主要采购类别
    main_categories = df['货物或应税劳务名称_大类'].dropna().unique()
    analysis_results['主要采购类别'] = list(main_categories)
    print(f"主要采购类别: {len(main_categories)}个类别")
    
    # 3. 主要采购类别占比
    category_stats = df.groupby('货物或应税劳务名称_大类')['金额'].agg(['sum', 'count']).reset_index()
    category_stats['占比'] = (category_stats['sum'] / total_amount * 100).round(2)
    category_stats = category_stats.sort_values('sum', ascending=False)
    category_stats.columns = ['采购类别', '金额', '发票张数', '占比(%)']
    analysis_results['采购类别占比'] = category_stats
    print("采购类别占比统计完成")
    
    # 4. 供应商集中度 (累计占比80%)
    supplier_stats = df.groupby('销方名称')['金额'].sum().reset_index()
    supplier_stats = supplier_stats.sort_values('金额', ascending=False)
    supplier_stats['累计金额'] = supplier_stats['金额'].cumsum()
    supplier_stats['累计占比'] = (supplier_stats['累计金额'] / total_amount * 100).round(2)
    supplier_concentration = supplier_stats[supplier_stats['累计占比'] <= 80].copy()
    supplier_concentration.columns = ['供应商名称', '采购金额', '累计金额', '累计占比(%)']
    analysis_results['供应商集中度'] = supplier_concentration
    print(f"供应商集中度: 前{len(supplier_concentration)}家供应商占比80%")
    
    # 5. 时间分布
    df['开票日期'] = pd.to_datetime(df['开票日期'], errors='coerce')
    df['月份'] = df['开票日期'].dt.to_period('M')
    monthly_stats = df.groupby('月份')['金额'].agg(['sum', 'count']).reset_index()
    monthly_stats['占比'] = (monthly_stats['sum'] / total_amount * 100).round(2)
    monthly_stats.columns = ['月份', '金额', '发票张数', '占比(%)']
    analysis_results['时间分布'] = monthly_stats
    print("时间分布统计完成")
    
    # 6. 高频采购 (数量排名前5)
    high_freq = df.groupby('货物或应税劳务名称').agg({
        '数量': 'sum',
        '金额': 'sum'
    }).reset_index()
    high_freq = high_freq.sort_values('数量', ascending=False).head(5)
    high_freq.columns = ['商品名称', '总数量', '总金额']
    analysis_results['高频采购'] = high_freq
    print("高频采购统计完成")
    
    return analysis_results

def compliance_analysis(df):
    """合规性分析"""
    compliance_results = {}
    
    # 1. 发票类型与来源
    invoice_type_stats = df.groupby('发票票种').agg({
        '金额': ['sum', 'count']
    }).reset_index()
    invoice_type_stats.columns = ['发票票种', '金额', '发票张数']
    compliance_results['发票类型与来源'] = invoice_type_stats
    print("发票类型与来源统计完成")
    
    # 2. 红冲发票统计
    red_invoices = df[df['金额'] < 0]
    red_count = len(red_invoices)
    red_amount = red_invoices['金额'].sum()
    red_stats = pd.DataFrame({
        '类型': ['红冲发票'],
        '发票张数': [red_count],
        '金额': [red_amount]
    })
    compliance_results['红冲发票统计'] = red_stats
    print(f"红冲发票: {red_count}张，金额: {red_amount:,.2f}")
    
    # 3. 特定业务类型发票
    special_business = df[df['特定业务类型'].notna()]
    if not special_business.empty:
        special_stats = special_business.groupby('特定业务类型').agg({
            '金额': ['sum', 'count']
        }).reset_index()
        special_stats.columns = ['特定业务类型', '金额', '发票张数']
    else:
        special_stats = pd.DataFrame(columns=['特定业务类型', '金额', '发票张数'])
    compliance_results['特定业务类型发票'] = special_stats
    print("特定业务类型发票统计完成")
    
    # 4. 异常发票
    abnormal_invoices = df[df['发票状态'] == '异常']
    abnormal_count = len(abnormal_invoices)
    abnormal_amount = abnormal_invoices['金额'].sum()
    abnormal_stats = pd.DataFrame({
        '状态': ['异常发票'],
        '发票张数': [abnormal_count],
        '金额': [abnormal_amount]
    })
    compliance_results['异常发票'] = abnormal_stats
    print(f"异常发票: {abnormal_count}张，金额: {abnormal_amount:,.2f}")
    
    # 5. 风险发票
    risk_invoices = df[df['发票风险等级'] != '正常']
    if not risk_invoices.empty:
        risk_stats = risk_invoices.groupby('发票风险等级').agg({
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
    
    print("\n开始进行经营情况分析...")
    business_results = business_analysis(df)
    
    print("\n开始进行合规性分析...")
    compliance_results = compliance_analysis(df)
    
    print("\n保存分析结果...")
    output_file = save_results(business_results, compliance_results, file_path)
    
    print_summary(business_results, compliance_results)
    
    print(f"\n分析完成！结果已保存至: {output_file}")

if __name__ == "__main__":
    main()
