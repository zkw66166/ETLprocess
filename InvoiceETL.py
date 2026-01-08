import pandas as pd
import numpy as np
from datetime import datetime
import os
from tkinter import filedialog, Tk, messagebox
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
        return output_folder_path
    except Exception as e:
        return None

def get_excel_files(folder_path):
    """获取文件夹中所有Excel文件"""
    excel_extensions = ['*.xlsx', '*.xls']
    excel_files = []
    
    for extension in excel_extensions:
        pattern = os.path.join(folder_path, extension)
        excel_files.extend(glob.glob(pattern))
    
    return excel_files

def load_administrative_codes():
    """加载行政区划代码映射表"""
    # 创建省份代码到省份名称的映射
    province_mapping = {
        '110000': '北京市',
        '120000': '天津市', 
        '130000': '河北省',
        '140000': '山西省',
        '150000': '内蒙古自治区',
        '210000': '辽宁省',
        '220000': '吉林省',
        '230000': '黑龙江省',
        '310000': '上海市',
        '320000': '江苏省',
        '330000': '浙江省',
        '340000': '安徽省',
        '350000': '福建省',
        '360000': '江西省',
        '370000': '山东省',
        '410000': '河南省',
        '420000': '湖北省',
        '430000': '湖南省',
        '440000': '广东省',
        '450000': '广西壮族自治区',
        '460000': '海南省',
        '500000': '重庆市',
        '510000': '四川省',
        '520000': '贵州省',
        '530000': '云南省',
        '540000': '西藏自治区',
        '610000': '陕西省',
        '620000': '甘肃省',
        '630000': '青海省',
        '640000': '宁夏回族自治区',
        '650000': '新疆维吾尔自治区',
        '710000': '台湾省',
        '810000': '香港特别行政区',
        '820000': '澳门特别行政区'
    }
    return province_mapping

def extract_province_from_tax_code(tax_code, province_mapping):
    """从税号中提取省份信息"""
    if pd.isna(tax_code) or len(str(tax_code)) < 8:
        return '未知地区'
    
    # 提取第3-8位作为区划代码
    area_code = str(tax_code)[2:8]
    
    # 取前两位作为省份代码，补充为6位
    province_code = area_code[:2] + '0000'
    
    return province_mapping.get(province_code, '未知地区')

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
        return None

def safe_mean(series):
    """安全计算平均数，去掉负数"""
    positive_values = series[series >= 0]
    return positive_values.mean() if len(positive_values) > 0 else 0

def safe_min(series):
    """安全计算最小值，去掉负数"""
    positive_values = series[series >= 0]
    return positive_values.min() if len(positive_values) > 0 else 0

def get_company_info(df, column_mapping):
    """获取公司基本信息"""
    company_info = {}
    
    # 获取公司名称（购买方名称）
    if check_column_exists(column_mapping, '购买方名称'):
        购买方名称 = get_column_value(df, column_mapping, '购买方名称', '未知公司')
        company_name = 购买方名称.dropna().iloc[0] if not 购买方名称.dropna().empty else '未知公司'
        company_info['公司名称'] = company_name
    else:
        company_info['公司名称'] = '未知公司'
    
    # 获取开票日期范围
    if check_column_exists(column_mapping, '开票日期'):
        开票日期 = get_column_value(df, column_mapping, '开票日期')
        开票日期_converted = pd.to_datetime(开票日期, errors='coerce')
        valid_dates = 开票日期_converted.dropna()
        if not valid_dates.empty:
            min_date = valid_dates.min().strftime('%Y-%m-%d')
            max_date = valid_dates.max().strftime('%Y-%m-%d')
            company_info['开票日期范围'] = f"{min_date} 至 {max_date}"
        else:
            company_info['开票日期范围'] = '无有效日期'
    else:
        company_info['开票日期范围'] = '无开票日期信息'
    
    # 当前日期
    company_info['当前日期'] = datetime.now().strftime('%Y-%m-%d')
    
    return company_info

def business_analysis(df, column_mapping, missing_columns):
    """经营情况分析"""
    analysis_results = {}
    
    # 1. 总采购金额 - 增加更多统计指标
    if check_column_exists(column_mapping, '金额'):
        金额 = get_column_value(df, column_mapping, '金额', 0)
        销方名称 = get_column_value(df, column_mapping, '销方名称', '未知供应商')
        
        total_amount = 金额.sum()
        supplier_count = 销方名称.nunique()
        invoice_count = len(df)
        avg_invoice_amount = safe_mean(金额)
        max_invoice_amount = 金额.max()
        min_invoice_amount = safe_min(金额)
        
        total_stats = pd.DataFrame({
            '指标': ['总采购金额', '供应商总数量', '发票总张数', '平均每张发票金额', '单张最大金额', '单张最小金额'],
            '数值': [total_amount, supplier_count, invoice_count, avg_invoice_amount, max_invoice_amount, min_invoice_amount]
        })
        analysis_results['总采购金额'] = total_stats
    else:
        missing_columns.append(('总采购金额', '金额'))
        analysis_results['总采购金额'] = pd.DataFrame(columns=['指标', '数值'])
    
    # 2. 主要采购类别
    if check_column_exists(column_mapping, '货物或应税劳务名称_大类'):
        货物大类 = get_column_value(df, column_mapping, '货物或应税劳务名称_大类', '未分类')
        main_categories = 货物大类.dropna().unique()
        analysis_results['主要采购类别'] = list(main_categories)
    else:
        missing_columns.append(('主要采购类别', '货物或应税劳务名称_大类'))
        analysis_results['主要采购类别'] = []
    
    # 3. 采购类别占比 - 增加更多统计指标
    if check_column_exists(column_mapping, '货物或应税劳务名称_大类') and check_column_exists(column_mapping, '金额'):
        货物大类 = get_column_value(df, column_mapping, '货物或应税劳务名称_大类', '未分类')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        销方名称 = get_column_value(df, column_mapping, '销方名称', '未知供应商')
        total_amount = 金额.sum()
        
        temp_df = pd.DataFrame({'大类': 货物大类, '金额': 金额, '供应商': 销方名称})
        category_stats = temp_df.groupby('大类').agg({
            '金额': ['sum', 'count', 'max']
        }).reset_index()
        
        # 计算平均值和最小值时去掉负数
        category_mean = temp_df.groupby('大类')['金额'].apply(safe_mean).reset_index()
        category_min = temp_df.groupby('大类')['金额'].apply(safe_min).reset_index()
        supplier_count = temp_df.groupby('大类')['供应商'].nunique().reset_index()
        
        category_stats.columns = ['采购类别', '总金额', '发票张数', '单证最大金额']
        category_stats['平均每张发票金额'] = category_mean['金额']
        category_stats['单张最小金额'] = category_min['金额']
        category_stats['供应商数量'] = supplier_count['供应商']
        category_stats['占比(%)'] = (category_stats['总金额'] / total_amount * 100).round(2)
        category_stats['平均每个供应商金额'] = (category_stats['总金额'] / category_stats['供应商数量']).round(2)
        category_stats = category_stats.sort_values('总金额', ascending=False)
        
        # 重新排列列的顺序
        category_stats = category_stats[['采购类别', '总金额', '发票张数', '占比(%)', '供应商数量', 
                                       '平均每个供应商金额', '平均每张发票金额', '单证最大金额', '单张最小金额']]
        analysis_results['采购类别占比'] = category_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '货物或应税劳务名称_大类'):
            missing_cols.append('货物或应税劳务名称_大类')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('采购类别占比', ','.join(missing_cols)))
        analysis_results['采购类别占比'] = pd.DataFrame(columns=['采购类别', '总金额', '发票张数', '占比(%)', '供应商数量', 
                                                            '平均每个供应商金额', '平均每张发票金额', '单证最大金额', '单张最小金额'])
    
    # 4. 明细采购类别 - 增加金额占比
    if check_column_exists(column_mapping, '货物或应税劳务名称') and check_column_exists(column_mapping, '金额'):
        货物名称 = get_column_value(df, column_mapping, '货物或应税劳务名称', '未知商品')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        
        temp_df = pd.DataFrame({'明细类别': 货物名称, '金额': 金额})
        detail_stats = temp_df.groupby('明细类别')['金额'].agg(['count', 'sum', 'max']).reset_index()
        
        # 计算平均值和最小值时去掉负数
        detail_mean = temp_df.groupby('明细类别')['金额'].apply(safe_mean).reset_index()
        detail_min = temp_df.groupby('明细类别')['金额'].apply(safe_min).reset_index()
        
        detail_stats.columns = ['明细类别', '发票数量', '总金额', '最大金额']
        detail_stats['平均金额'] = detail_mean['金额']
        detail_stats['最小金额'] = detail_min['金额']
        detail_stats['金额占比(%)'] = (detail_stats['总金额'] / total_amount * 100).round(2)
        detail_stats = detail_stats.sort_values('总金额', ascending=False)
        
        # 重新排列列的顺序
        detail_stats = detail_stats[['明细类别', '发票数量', '总金额', '金额占比(%)', '平均金额', '最大金额', '最小金额']]
        analysis_results['明细采购类别'] = detail_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '货物或应税劳务名称'):
            missing_cols.append('货物或应税劳务名称')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('明细采购类别', ','.join(missing_cols)))
        analysis_results['明细采购类别'] = pd.DataFrame(columns=['明细类别', '发票数量', '总金额', '金额占比(%)', '平均金额', '最大金额', '最小金额'])
    
    # 5. 供应商集中度 - 修改为累计占比达到80%
    if check_column_exists(column_mapping, '销方名称') and check_column_exists(column_mapping, '金额'):
        销方名称 = get_column_value(df, column_mapping, '销方名称', '未知供应商')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        temp_df = pd.DataFrame({'供应商': 销方名称, '金额': 金额})
        supplier_stats = temp_df.groupby('供应商')['金额'].sum().reset_index()
        supplier_stats = supplier_stats.sort_values('金额', ascending=False)
        supplier_stats['累计金额'] = supplier_stats['金额'].cumsum()
        supplier_stats['累计占比'] = (supplier_stats['累计金额'] / total_amount * 100).round(2)
        
        # 找到累计占比达到80%的供应商
        supplier_concentration = supplier_stats[supplier_stats['累计占比'] <= 80].copy()
        # 如果没有达到80%的，至少包含前10名供应商
        if len(supplier_concentration) == 0:
            supplier_concentration = supplier_stats.head(10).copy()
        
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
    
    # 6. 时间分布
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
    
    # 7. 高频采购 - 增加金额占比
    if (check_column_exists(column_mapping, '货物或应税劳务名称') and 
        check_column_exists(column_mapping, '数量') and 
        check_column_exists(column_mapping, '金额')):
        货物名称 = get_column_value(df, column_mapping, '货物或应税劳务名称', '未知商品')
        数量 = get_column_value(df, column_mapping, '数量', 0)
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        
        temp_df = pd.DataFrame({'商品名称': 货物名称, '数量': 数量, '金额': 金额})
        high_freq = temp_df.groupby('商品名称').agg({
            '数量': 'sum',
            '金额': ['sum', 'count', 'max']
        }).reset_index()
        
        # 计算平均值和最小值时去掉负数
        high_freq_mean = temp_df.groupby('商品名称')['金额'].apply(safe_mean).reset_index()
        high_freq_min = temp_df.groupby('商品名称')['金额'].apply(safe_min).reset_index()
        
        high_freq.columns = ['商品名称', '总数量', '总金额', '发票张数', '单证最大金额']
        high_freq['平均每张发票金额'] = high_freq_mean['金额']
        high_freq['单张最小金额'] = high_freq_min['金额']
        high_freq['金额占比(%)'] = (high_freq['总金额'] / total_amount * 100).round(2)
        high_freq = high_freq.sort_values('总数量', ascending=False).head(10)
        
        # 重新排列列的顺序
        high_freq = high_freq[['商品名称', '总数量', '总金额', '金额占比(%)', '发票张数', '平均每张发票金额', '单证最大金额', '单张最小金额']]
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
        analysis_results['高频采购'] = pd.DataFrame(columns=['商品名称', '总数量', '总金额', '金额占比(%)', '发票张数', '平均每张发票金额', '单证最大金额', '单张最小金额'])
    
    return analysis_results

def special_category_analysis(df, column_mapping, missing_columns):
    """特殊类别分析 - 增加金额占比"""
    special_results = {}
    
    if check_column_exists(column_mapping, '货物或应税劳务名称') and check_column_exists(column_mapping, '金额'):
        货物名称 = get_column_value(df, column_mapping, '货物或应税劳务名称', '未知商品')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        
        # 定义特殊类别的关键词
        special_categories = {
            '购物卡': ['购物卡', '预付卡', '储值卡', '会员卡'],
            '餐饮': ['餐饮', '餐费', '饮料', '酒水', '茶水', '咖啡', '奶茶', '快餐', '正餐', '聚餐'],
            '食品': ['食品', '副食', '茶', '零食', '糖果', '饼干', '面包', '牛奶', '酸奶', '水果', '蔬菜', '肉类', '海鲜'],
            '珠宝': ['珠宝', '首饰', '黄金', '白银', '钻石', '玉器', '手表', '项链', '戒指', '耳环'],
            '化妆品': ['化妆品', '护肤品', '洗面奶', '爽肤水', '面霜', '面膜', '口红', '粉底', '眼影', '香水']
        }
        
        # 创建一个完整的结果DataFrame
        all_results = []
        
        for category, keywords in special_categories.items():
            # 创建匹配掩码
            mask = pd.Series([False] * len(货物名称))
            for keyword in keywords:
                mask = mask | 货物名称.str.contains(keyword, case=False, na=False)
            
            if mask.any():
                filtered_amounts = 金额[mask]
                category_stats = {
                    '类别': category,
                    '发票张数': len(filtered_amounts),
                    '总金额': filtered_amounts.sum(),
                    '金额占比(%)': (filtered_amounts.sum() / total_amount * 100).round(2),
                    '平均金额': safe_mean(filtered_amounts),
                    '最大金额': filtered_amounts.max(),
                    '最小金额': safe_min(filtered_amounts)
                }
            else:
                category_stats = {
                    '类别': category,
                    '发票张数': 0,
                    '总金额': 0,
                    '金额占比(%)': 0,
                    '平均金额': 0,
                    '最大金额': 0,
                    '最小金额': 0
                }
            
            all_results.append(category_stats)
        
        special_category_df = pd.DataFrame(all_results)
        special_results['特殊类别统计'] = special_category_df
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '货物或应税劳务名称'):
            missing_cols.append('货物或应税劳务名称')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('特殊类别统计', ','.join(missing_cols)))
        special_results['特殊类别统计'] = pd.DataFrame(columns=['类别', '发票张数', '总金额', '金额占比(%)', '平均金额', '最大金额', '最小金额'])
    
    return special_results

def regional_analysis(df, column_mapping, missing_columns):
    """地区分析 - 增加金额占比"""
    regional_results = {}
    
    if check_column_exists(column_mapping, '销方识别号') and check_column_exists(column_mapping, '金额'):
        销方识别号 = get_column_value(df, column_mapping, '销方识别号')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        
        # 加载省份映射
        province_mapping = load_administrative_codes()
        
        # 提取省份信息
        省份 = 销方识别号.apply(lambda x: extract_province_from_tax_code(x, province_mapping))
        
        temp_df = pd.DataFrame({'省份': 省份, '金额': 金额})
        regional_stats = temp_df.groupby('省份')['金额'].agg(['count', 'sum', 'max']).reset_index()
        
        # 计算平均值和最小值时去掉负数
        regional_mean = temp_df.groupby('省份')['金额'].apply(safe_mean).reset_index()
        regional_min = temp_df.groupby('省份')['金额'].apply(safe_min).reset_index()
        
        regional_stats.columns = ['省份', '发票张数', '总金额', '最大金额']
        regional_stats['平均金额'] = regional_mean['金额']
        regional_stats['最小金额'] = regional_min['金额']
        regional_stats['金额占比(%)'] = (regional_stats['总金额'] / total_amount * 100).round(2)
        regional_stats = regional_stats.sort_values('总金额', ascending=False)
        
        # 重新排列列的顺序
        regional_stats = regional_stats[['省份', '发票张数', '总金额', '金额占比(%)', '平均金额', '最大金额', '最小金额']]
        regional_results['地区分布统计'] = regional_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '销方识别号'):
            missing_cols.append('销方识别号')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('地区分布统计', ','.join(missing_cols)))
        regional_results['地区分布统计'] = pd.DataFrame(columns=['省份', '发票张数', '总金额', '金额占比(%)', '平均金额', '最大金额', '最小金额'])
    
    return regional_results

def tax_analysis(df, column_mapping, missing_columns):
    """税率分析 - 增加金额占比"""
    tax_results = {}
    
    if (check_column_exists(column_mapping, '税率') and 
        check_column_exists(column_mapping, '货物或应税劳务名称_大类') and 
        check_column_exists(column_mapping, '金额')):
        税率 = get_column_value(df, column_mapping, '税率', 0)
        货物大类 = get_column_value(df, column_mapping, '货物或应税劳务名称_大类', '未分类')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
        
        temp_df = pd.DataFrame({'税率': 税率, '商品服务类型': 货物大类, '金额': 金额})
        tax_stats = temp_df.groupby(['税率', '商品服务类型'])['金额'].agg(['count', 'sum', 'max']).reset_index()
        
        # 计算平均值和最小值时去掉负数
        tax_mean = temp_df.groupby(['税率', '商品服务类型'])['金额'].apply(safe_mean).reset_index()
        tax_min = temp_df.groupby(['税率', '商品服务类型'])['金额'].apply(safe_min).reset_index()
        
        tax_stats.columns = ['税率', '商品服务类型', '发票张数', '总金额', '最大金额']
        tax_stats['平均金额'] = tax_mean['金额']
        tax_stats['最小金额'] = tax_min['金额']
        tax_stats['金额占比(%)'] = (tax_stats['总金额'] / total_amount * 100).round(2)
        tax_stats = tax_stats.sort_values(['税率', '总金额'], ascending=[True, False])
        
        # 重新排列列的顺序
        tax_stats = tax_stats[['税率', '商品服务类型', '发票张数', '总金额', '金额占比(%)', '平均金额', '最大金额', '最小金额']]
        tax_results['税率统计'] = tax_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '税率'):
            missing_cols.append('税率')
        if not check_column_exists(column_mapping, '货物或应税劳务名称_大类'):
            missing_cols.append('货物或应税劳务名称_大类')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('税率统计', ','.join(missing_cols)))
        tax_results['税率统计'] = pd.DataFrame(columns=['税率', '商品服务类型', '发票张数', '总金额', '金额占比(%)', '平均金额', '最大金额', '最小金额'])
    
    return tax_results

def compliance_analysis(df, column_mapping, missing_columns):
    """合规性分析"""
    compliance_results = {}
    
    # 获取总金额用于计算占比
    if check_column_exists(column_mapping, '金额'):
        金额 = get_column_value(df, column_mapping, '金额', 0)
        total_amount = 金额.sum()
    else:
        total_amount = 1  # 避免除零错误
    
    # 1. 发票类型与来源 - 增加金额占比
    if check_column_exists(column_mapping, '发票票种') and check_column_exists(column_mapping, '金额'):
        发票票种 = get_column_value(df, column_mapping, '发票票种', '未知票种')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        temp_df = pd.DataFrame({'票种': 发票票种, '金额': 金额})
        invoice_type_stats = temp_df.groupby('票种')['金额'].agg(['sum', 'count', 'max']).reset_index()
        
        # 计算平均值和最小值时去掉负数
        invoice_mean = temp_df.groupby('票种')['金额'].apply(safe_mean).reset_index()
        invoice_min = temp_df.groupby('票种')['金额'].apply(safe_min).reset_index()
        
        invoice_type_stats.columns = ['发票票种', '总金额', '发票张数', '单证最大金额']
        invoice_type_stats['平均每张发票金额'] = invoice_mean['金额']
        invoice_type_stats['单张最小金额'] = invoice_min['金额']
        invoice_type_stats['金额占比(%)'] = (invoice_type_stats['总金额'] / total_amount * 100).round(2)
        
        # 重新排列列的顺序
        invoice_type_stats = invoice_type_stats[['发票票种', '总金额', '金额占比(%)', '发票张数', '平均每张发票金额', '单证最大金额', '单张最小金额']]
        compliance_results['发票类型与来源'] = invoice_type_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '发票票种'):
            missing_cols.append('发票票种')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('发票类型与来源', ','.join(missing_cols)))
        compliance_results['发票类型与来源'] = pd.DataFrame(columns=['发票票种', '总金额', '金额占比(%)', '发票张数', '平均每张发票金额', '单证最大金额', '单张最小金额'])
    
    # 2. 红冲发票统计 - 按月份统计，增加金额占比
    if check_column_exists(column_mapping, '金额') and check_column_exists(column_mapping, '开票日期'):
        金额 = get_column_value(df, column_mapping, '金额', 0)
        开票日期 = get_column_value(df, column_mapping, '开票日期')
        开票日期_converted = pd.to_datetime(开票日期, errors='coerce')
        月份 = 开票日期_converted.dt.to_period('M')
        
        red_mask = 金额 < 0
        if red_mask.any():
            red_df = pd.DataFrame({'月份': 月份[red_mask], '金额': 金额[red_mask]})
            red_monthly = red_df.groupby('月份')['金额'].agg(['count', 'sum', 'max']).reset_index()
            
            # 对于红冲发票，平均值和最小值不需要去掉负数，因为红冲本身就是负数
            red_mean = red_df.groupby('月份')['金额'].mean().reset_index()
            red_min = red_df.groupby('月份')['金额'].min().reset_index()
            
            red_monthly.columns = ['月份', '红冲发票张数', '红冲金额', '单证最大金额']
            red_monthly['平均每张发票金额'] = red_mean['金额']
            red_monthly['单张最小金额'] = red_min['金额']
            red_monthly['金额占比(%)'] = (abs(red_monthly['红冲金额']) / total_amount * 100).round(2)
            
            # 重新排列列的顺序
            red_monthly = red_monthly[['月份', '红冲发票张数', '红冲金额', '金额占比(%)', '平均每张发票金额', '单证最大金额', '单张最小金额']]
        else:
            red_monthly = pd.DataFrame(columns=['月份', '红冲发票张数', '红冲金额', '金额占比(%)', '平均每张发票金额', '单证最大金额', '单张最小金额'])
        compliance_results['红冲发票统计'] = red_monthly
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        if not check_column_exists(column_mapping, '开票日期'):
            missing_cols.append('开票日期')
        missing_columns.append(('红冲发票统计', ','.join(missing_cols)))
        compliance_results['红冲发票统计'] = pd.DataFrame(columns=['月份', '红冲发票张数', '红冲金额', '金额占比(%)', '平均每张发票金额', '单证最大金额', '单张最小金额'])
    
    # 3. 特定业务类型发票 - 按月份统计
    if (check_column_exists(column_mapping, '特定业务类型') and 
        check_column_exists(column_mapping, '金额') and 
        check_column_exists(column_mapping, '开票日期')):
        特定业务类型 = get_column_value(df, column_mapping, '特定业务类型')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        开票日期 = get_column_value(df, column_mapping, '开票日期')
        开票日期_converted = pd.to_datetime(开票日期, errors='coerce')
        月份 = 开票日期_converted.dt.to_period('M')
        
        special_mask = 特定业务类型.notna()
        if special_mask.any():
            special_df = pd.DataFrame({
                '月份': 月份[special_mask], 
                '业务类型': 特定业务类型[special_mask], 
                '金额': 金额[special_mask]
            })
            special_monthly = special_df.groupby(['月份', '业务类型'])['金额'].agg(['count', 'sum', 'max']).reset_index()
            
            # 计算平均值和最小值时去掉负数
            special_mean = special_df.groupby(['月份', '业务类型'])['金额'].apply(safe_mean).reset_index()
            special_min = special_df.groupby(['月份', '业务类型'])['金额'].apply(safe_min).reset_index()
            
            special_monthly.columns = ['月份', '特定业务类型', '发票张数', '金额', '单证最大金额']
            special_monthly['平均每张发票金额'] = special_mean['金额']
            special_monthly['单张最小金额'] = special_min['金额']
        else:
            special_monthly = pd.DataFrame(columns=['月份', '特定业务类型', '发票张数', '金额', '平均每张发票金额', '单证最大金额', '单张最小金额'])
        compliance_results['特定业务类型发票'] = special_monthly
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '特定业务类型'):
            missing_cols.append('特定业务类型')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        if not check_column_exists(column_mapping, '开票日期'):
            missing_cols.append('开票日期')
        missing_columns.append(('特定业务类型发票', ','.join(missing_cols)))
        compliance_results['特定业务类型发票'] = pd.DataFrame(columns=['月份', '特定业务类型', '发票张数', '金额', '平均每张发票金额', '单证最大金额', '单张最小金额'])
    
    # 4. 异常发票 - 增加金额占比
    if check_column_exists(column_mapping, '发票状态') and check_column_exists(column_mapping, '金额'):
        发票状态 = get_column_value(df, column_mapping, '发票状态', '正常')
        金额 = get_column_value(df, column_mapping, '金额', 0)
        abnormal_mask = 发票状态 == '异常'
        abnormal_count = abnormal_mask.sum()
        abnormal_amount = 金额[abnormal_mask].sum()
        abnormal_ratio = (abnormal_amount / total_amount * 100).round(2) if total_amount > 0 else 0
        abnormal_stats = pd.DataFrame({
            '状态': ['异常发票'],
            '发票张数': [abnormal_count],
            '金额': [abnormal_amount],
            '金额占比(%)': [abnormal_ratio]
        })
        compliance_results['异常发票'] = abnormal_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '发票状态'):
            missing_cols.append('发票状态')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('异常发票', ','.join(missing_cols)))
        compliance_results['异常发票'] = pd.DataFrame(columns=['状态', '发票张数', '金额', '金额占比(%)'])
    
    # 5. 风险发票 - 增加金额占比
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
            risk_stats['金额占比(%)'] = (risk_stats['金额'] / total_amount * 100).round(2)
            
            # 重新排列列的顺序
            risk_stats = risk_stats[['风险等级', '金额', '金额占比(%)', '发票张数']]
        else:
            risk_stats = pd.DataFrame(columns=['风险等级', '金额', '金额占比(%)', '发票张数'])
        compliance_results['风险发票'] = risk_stats
    else:
        missing_cols = []
        if not check_column_exists(column_mapping, '发票风险等级'):
            missing_cols.append('发票风险等级')
        if not check_column_exists(column_mapping, '金额'):
            missing_cols.append('金额')
        missing_columns.append(('风险发票', ','.join(missing_cols)))
        compliance_results['风险发票'] = pd.DataFrame(columns=['风险等级', '金额', '金额占比(%)', '发票张数'])
    
    return compliance_results

def save_results(business_results, compliance_results, tax_results, special_results, regional_results, company_info, original_filename, missing_columns, output_folder):
    """保存分析结果到Excel文件"""
    # 生成新文件名，保存到输出文件夹
    current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = os.path.splitext(os.path.basename(original_filename))[0]
    output_filename = os.path.join(output_folder, f"{base_name}_分析结果_{current_time}.xlsx")
    
    with pd.ExcelWriter(output_filename, engine='openpyxl') as writer:
        
        # 第一张表：公司基本信息
        company_df = pd.DataFrame({
            '项目': ['公司名称', '开票日期范围', '当前日期'],
            '内容': [company_info['公司名称'], company_info['开票日期范围'], company_info['当前日期']]
        })
        company_df.to_excel(writer, sheet_name='公司基本信息', index=False)
        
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
            total_df.to_excel(writer, sheet_name='总采购金额', index=False)
        else:
            business_results['总采购金额'].to_excel(writer, sheet_name='总采购金额', index=False)
        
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
        
        # 明细采购类别 - 新增
        if '明细采购类别' in missing_info:
            detail_df = pd.DataFrame({
                'A1': [missing_info['明细采购类别']]
            })
            detail_df.to_excel(writer, sheet_name='明细采购类别', index=False)
        else:
            business_results['明细采购类别'].to_excel(writer, sheet_name='明细采购类别', index=False)
        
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
        
        # 特殊类别统计 - 新增
        if '特殊类别统计' in missing_info:
            special_cat_df = pd.DataFrame({
                'A1': [missing_info['特殊类别统计']]
            })
            special_cat_df.to_excel(writer, sheet_name='特殊类别统计', index=False)
        else:
            special_results['特殊类别统计'].to_excel(writer, sheet_name='特殊类别统计', index=False)
        
        # 地区分布统计 - 新增
        if '地区分布统计' in missing_info:
            regional_df = pd.DataFrame({
                'A1': [missing_info['地区分布统计']]
            })
            regional_df.to_excel(writer, sheet_name='地区分布统计', index=False)
        else:
            regional_results['地区分布统计'].to_excel(writer, sheet_name='地区分布统计', index=False)
        
        # 税率统计
        if '税率统计' in missing_info:
            tax_df = pd.DataFrame({
                'A1': [missing_info['税率统计']]
            })
            tax_df.to_excel(writer, sheet_name='税率统计', index=False)
        else:
            tax_results['税率统计'].to_excel(writer, sheet_name='税率统计', index=False)
        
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
        
        # 获取公司基本信息
        company_info = get_company_info(df, column_mapping)
        
        # 进行分析
        business_results = business_analysis(df, column_mapping, missing_columns)
        compliance_results = compliance_analysis(df, column_mapping, missing_columns)
        tax_results = tax_analysis(df, column_mapping, missing_columns)
        special_results = special_category_analysis(df, column_mapping, missing_columns)
        regional_results = regional_analysis(df, column_mapping, missing_columns)
        
        # 保存结果
        output_file = save_results(business_results, compliance_results, tax_results, special_results, regional_results, company_info, file_path, missing_columns, output_folder)
        
        return True, output_file
        
    except Exception as e:
        return False, str(e)

def get_batch_summary(total_files, success_count, failed_files, output_folder):
    """生成批量处理摘要信息"""
    summary = f"""批量处理完成统计

总文件数: {total_files}
成功处理: {success_count}
处理失败: {len(failed_files)}
成功率: {(success_count/total_files*100):.1f}%

结果保存在: {output_folder}"""
    
    if failed_files:
        summary += "\n\n失败文件列表:\n"
        for i, (file_path, error) in enumerate(failed_files, 1):
            summary += f"{i}. {os.path.basename(file_path)}\n   错误: {error}\n"
    
    return summary

def main():
    """主函数"""
    # 选择文件夹
    source_folder = select_folder()
    if not source_folder:
        messagebox.showwarning("警告", "未选择文件夹，程序退出")
        return
    
    # 创建输出文件夹
    output_folder = create_output_folder(source_folder)
    if not output_folder:
        messagebox.showerror("错误", "创建输出文件夹失败，程序退出")
        return
    
    # 获取所有Excel文件
    excel_files = get_excel_files(source_folder)
    
    if not excel_files:
        messagebox.showwarning("警告", "在选择的文件夹中未找到Excel文件")
        return
    
    # 批量处理文件
    success_count = 0
    failed_files = []
    
    for file_path in excel_files:
        success, result = process_single_file(file_path, output_folder)
        
        if success:
            success_count += 1
        else:
            failed_files.append((file_path, result))
    
    # 生成摘要信息
    summary = get_batch_summary(len(excel_files), success_count, failed_files, output_folder)
    
    # 弹窗显示完成信息
    if success_count == len(excel_files):
        messagebox.showinfo("处理完成", f"批量分析全部完成！\n\n{summary}")
    else:
        messagebox.showwarning("处理完成", f"批量分析完成，部分文件处理失败！\n\n{summary}")

if __name__ == "__main__":
    main()
