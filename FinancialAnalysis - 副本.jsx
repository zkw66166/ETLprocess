import React, { useState, useEffect } from 'react';
import {
    BarChart3,
    Database,
    TrendingUp,
    TrendingDown,
    AlertTriangle,
    FileText,
    Shield,
    Settings,
    Users,
    Home,
    Search,
    Bell,
    Menu,
    X,
    DollarSign,
    PieChart,
    Activity,
    Target,
    Brain,
    Calculator,
    Download,
    Filter,
    Calendar,
    RefreshCw,
    Eye,
    Layers,
    Monitor,
    Zap,
    LineChart,
    Plus,
    Share2,
    Clock,
    User,
    Mail,
    Smartphone,
    MessageSquare,
    Check,
    Edit,
    Trash2,
    ChevronDown,
    ChevronRight,
    Info,
    Percent,
    Timer,
    Building,
    CreditCard,
    Gauge,
    TrendingUp as Growth,
    Droplets,
    Play,
    Sliders,
    RotateCcw,
    Upload,
    FileSpreadsheet,
    Clipboard,
    ArrowUpDown,
    BarChart2,
    TreePine as TreeChart,
    ScatterChart,
    Briefcase,
    Scale,
    CircleDollarSign,
    Globe,
    Lightbulb,
    BookOpen,
    HelpCircle,
    Star,
    Bookmark,
    Share,
    Save,
    ArrowLeft,
    Printer
} from 'lucide-react';
import AnalysisToolsModule from './AnalysisToolsModule';
import {
    generateInvestmentAnalysisReportHTML,
    getInvestmentAnalysisReportData
} from '../../report/InvestmentAnalysisReport';

import {
    generateCreditAssessmentReportHTML,
    getCreditAssessmentReportData
} from '../../report/CreditAssessmentReport';

import {
    generateManagementImprovementReportHTML,
    getManagementImprovementReportData
} from '../../report/ManagementImprovementReport';

import {
    generateMergerDueDiligenceReportHTML,
    getMergerDueDiligenceReportData
} from '../../report/MergerDueDiligenceReport';


const FinancialAnalysisSystem = ({ selectedCompany, userType, currentTime }) => {
    // 页面状态管理
    const [activeMainTab, setActiveMainTab] = useState('analysis');
    const [analysisPurpose, setAnalysisPurpose] = useState('investment'); // 新增：分析目的
    const [analysisProgress, setAnalysisProgress] = useState(0);
    const [showDetailModal, setShowDetailModal] = useState(false);
    const [showReportSettingsModal, setShowReportSettingsModal] = useState(false);
    const [selectedModule, setSelectedModule] = useState(null);
    const [selectedReports, setSelectedReports] = useState([]);
    const [selectedTimeRange, setSelectedTimeRange] = useState('90');
    const [selectedScenario, setSelectedScenario] = useState('base');
    const [expandedSections, setExpandedSections] = useState({});
    const [showReportPage, setShowReportPage] = useState(false);
    const [currentReportType, setCurrentReportType] = useState(null);
    const [reportHTML, setReportHTML] = useState('');

    // 筛选设置
    const [filterSettings, setFilterSettings] = useState({
        period: 'current',
        dimension: 'all',
        comparison: 'industry'
    });

    // 分析目的配置
    const analysisPurposes = {
        investment: {
            name: '投资决策分析',
            description: '股权投资者视角：关注未来价值创造和风险回报',
            icon: TrendingUp,
            color: 'blue',
            focusAreas: ['盈利能力', '成长能力', '现金流创造', '估值水平', '资本效率'],
            primaryIndicators: ['ROE', 'ROA', 'ROIC', 'P/E', 'PEG', 'FCF', '增长率']
        },
        credit: {
            name: '信贷评估分析',
            description: '债权人视角：关注本金安全性和偿债能力',
            icon: Shield,
            color: 'green',
            focusAreas: ['偿债能力', '现金流稳定性', '资产质量', '财务风险'],
            primaryIndicators: ['流动比率', '速动比率', '利息保障倍数', '资产负债率', 'DSCR', 'Z-Score']
        },
        management: {
            name: '管理改进分析',
            description: '内部管理者视角：关注运营效率和战略执行',
            icon: Target,
            color: 'purple',
            focusAreas: ['营运效率', '成本控制', '预算执行', '绩效评估'],
            primaryIndicators: ['周转率', '成本费用率', '预算差异', '杜邦分析', 'EVA']
        },
        merger: {
            name: '并购尽调分析',
            description: '买方视角：关注风险识别和价值验证',
            icon: Building,
            color: 'orange',
            focusAreas: ['财务质量', '资产负债真实性', '盈利可持续性', '协同效应'],
            primaryIndicators: ['调整后指标', '或有负债', '资产质量', '盈利质量', '协同价值']
        }
    };

    // 完整的财务数据模型
    const financialData = {
        basic: {
            totalRevenue: 120000000, // 1.2亿
            netProfit: 28000000, // 2800万
            totalAssets: 150000000, // 1.5亿
            totalLiabilities: 60000000, // 6000万
            shareholderEquity: 90000000, // 9000万
            operatingCashFlow: 35000000, // 3500万
            fixedAssets: 80000000, // 8000万
            currentAssets: 70000000, // 7000万
            currentLiabilities: 25000000, // 2500万
            longTermDebt: 35000000, // 3500万
            inventory: 20000000, // 2000万
            accountsReceivable: 18000000, // 1800万
            accountsPayable: 15000000, // 1500万
            interestExpense: 2500000, // 250万
            ebitda: 32000000, // 3200万
            capex: 8000000, // 800万
            operatingIncome: 30000000, // 3000万
            grossProfit: 48000000, // 4800万
            costOfGoodsSold: 72000000, // 7200万
        },
        ratios: {
            // 偿债能力指标
            currentRatio: 2.8, // 流动比率
            quickRatio: 2.0, // 速动比率
            cashRatio: 1.2, // 现金比率
            debtToAssetRatio: 0.40, // 资产负债率
            debtToEquityRatio: 0.67, // 产权比率
            interestCoverageRatio: 12.8, // 利息保障倍数
            longTermDebtRatio: 0.28, // 长期负债比率

            // 营运能力指标
            receivablesTurnover: 6.67, // 应收账款周转率
            receivablesDays: 54.7, // 应收账款周转天数
            inventoryTurnover: 3.6, // 存货周转率
            inventoryDays: 101.4, // 存货周转天数
            payablesTurnover: 4.8, // 应付账款周转率
            payablesDays: 76.0, // 应付账款周转天数
            totalAssetTurnover: 0.8, // 总资产周转率
            fixedAssetTurnover: 1.5, // 固定资产周转率
            operatingCycle: 156.1, // 营业周期
            cashConversionCycle: 80.1, // 现金周转期

            // 盈利能力指标
            grossMargin: 0.40, // 毛利率
            operatingMargin: 0.25, // 营业利润率
            netMargin: 0.233, // 销售净利率
            roa: 0.187, // 总资产净利率
            roe: 0.311, // 净资产收益率
            roic: 0.267, // 投入资本回报率
            costProfitRatio: 0.389, // 成本费用利润率

            // 发展能力指标
            revenueGrowthRate: 0.125, // 营业收入增长率
            profitGrowthRate: 0.18, // 净利润增长率
            assetGrowthRate: 0.095, // 总资产增长率
            equityGrowthRate: 0.12, // 净资产增长率
            sustainableGrowthRate: 0.22, // 可持续增长率

            // 现金流指标
            operatingCashFlowRatio: 1.25, // 净利润现金比率
            salesCashRatio: 0.96, // 营业收入现金比率
            cashFlowToCurrentLiabilitiesRatio: 1.4, // 现金流动负债比率
            cashFlowToDebtRatio: 0.583, // 现金债务总额比率
            freeCashFlow: 27000000, // 自由现金流

            // 估值指标（投资决策专用）
            pe: 15.2, // 市盈率
            pb: 2.1, // 市净率
            ps: 1.8, // 市销率
            peg: 0.84, // PEG比率
            evToEbitda: 12.5, // EV/EBITDA

            // 风险预警指标
            zScore: 2.85, // Z-Score
            fScore: 7, // F-Score

            // 杜邦分析
            dupont: {
                roe: 0.311,
                netMargin: 0.233,
                assetTurnover: 0.8,
                equityMultiplier: 1.67
            }
        },
        trends: {
            revenue: [85000000, 92000000, 101000000, 112000000, 120000000],
            profit: [18000000, 21000000, 23000000, 26000000, 28000000],
            Droplets: [22000000, 26000000, 29000000, 32000000, 35000000],
            assets: [120000000, 128000000, 137000000, 145000000, 150000000],
            equity: [70000000, 75000000, 80000000, 85000000, 90000000]
        },
        yearOverYear: {
            revenue: { current: 120000000, previous: 112000000, change: 0.071 },
            profit: { current: 28000000, previous: 26000000, change: 0.077 },
            roa: { current: 0.187, previous: 0.179, change: 0.045 },
            roe: { current: 0.311, previous: 0.306, change: 0.016 }
        }
    };

    // 根据分析目的获取预测预警配置
    const getPredictionByPurpose = (purpose) => {
        switch (purpose) {
            case 'investment':
                return {
                    title: '投资风险与机会预警',
                    description: '关注估值风险、成长性变化、盈利质量和市场机会',
                    keyMetrics: [
                        { name: '估值风险', score: 25, color: 'green', description: 'P/E相对合理，PEG<1' },
                        { name: '成长性预警', score: 15, color: 'yellow', description: '增长率可能放缓' },
                        { name: '盈利质量', score: 10, color: 'green', description: '现金流质量良好' },
                        { name: '市场机会', score: 35, color: 'blue', description: '行业景气度上升' }
                    ],
                    scenarios: {
                        optimistic: { probability: 25, description: '市场扩张，业绩超预期', impact: 'ROE提升至35%+' },
                        base: { probability: 50, description: '稳定增长，符合预期', impact: 'ROE维持30%左右' },
                        pessimistic: { probability: 25, description: '竞争加剧，增长放缓', impact: 'ROE下降至25%' }
                    },
                    recommendations: [
                        '密切关注竞争对手动态',
                        '监控核心财务指标变化',
                        '评估退出时机和策略'
                    ]
                };
            case 'credit':
                return {
                    title: '信贷风险预警系统',
                    description: '关注偿债能力恶化、现金流紧张和担保风险',
                    keyMetrics: [
                        { name: '流动性风险', score: 20, color: 'green', description: '流动比率充足' },
                        { name: '偿债风险', score: 30, color: 'yellow', description: '利息保障倍数下降' },
                        { name: '担保风险', score: 15, color: 'green', description: '对外担保可控' },
                        { name: '现金流风险', score: 40, color: 'red', description: '经营现金流波动大' }
                    ],
                    scenarios: {
                        optimistic: { probability: 20, description: '经营改善，现金流稳定', impact: '降级风险为低' },
                        base: { probability: 60, description: '维持现状，密切监控', impact: '维持当前评级' },
                        pessimistic: { probability: 20, description: '现金流恶化，偿债压力', impact: '可能下调评级' }
                    },
                    recommendations: [
                        '要求提供额外担保',
                        '缩短贷款期限',
                        '增加财务限制性条款'
                    ]
                };
            case 'management':
                return {
                    title: '经营管理预警系统',
                    description: '关注运营效率下降、成本失控和预算偏差',
                    keyMetrics: [
                        { name: '营运效率', score: 25, color: 'yellow', description: '周转率有待提升' },
                        { name: '成本控制', score: 20, color: 'green', description: '成本控制良好' },
                        { name: '预算偏差', score: 30, color: 'red', description: '收入未达预期' },
                        { name: '绩效指标', score: 15, color: 'yellow', description: 'KPI完成率偏低' }
                    ],
                    scenarios: {
                        optimistic: { probability: 30, description: '运营优化见效，效率提升', impact: '超额完成年度目标' },
                        base: { probability: 50, description: '按计划推进，稳步改善', impact: '基本完成年度目标' },
                        pessimistic: { probability: 20, description: '改进措施效果有限', impact: '难以完成年度目标' }
                    },
                    recommendations: [
                        '加强应收账款催收',
                        '优化库存管理流程',
                        '制定成本削减计划'
                    ]
                };
            case 'merger':
                return {
                    title: '并购风险识别系统',
                    description: '关注财务数据真实性、隐性负债和整合风险',
                    keyMetrics: [
                        { name: '财务真实性', score: 15, color: 'green', description: '未发现重大异常' },
                        { name: '隐性负债', score: 25, color: 'yellow', description: '部分或有负债需关注' },
                        { name: '整合风险', score: 35, color: 'red', description: '文化差异较大' },
                        { name: '协同效应', score: 20, color: 'blue', description: '预期协同效应可实现' }
                    ],
                    scenarios: {
                        optimistic: { probability: 25, description: '整合顺利，协同效应超预期', impact: '价值创造15%+' },
                        base: { probability: 50, description: '按计划整合，实现预期协同', impact: '价值创造10%' },
                        pessimistic: { probability: 25, description: '整合困难，协同效应有限', impact: '价值创造<5%' }
                    },
                    recommendations: [
                        '制定详细整合计划',
                        '建立风险监控机制',
                        '评估关键人员保留'
                    ]
                };
            default:
                return null;
        }
    };

    // 根据分析目的获取报告模板配置
    const getReportTemplatesByPurpose = (purpose) => {
        const purposeSpecificTemplates = {
            investment: [
                {
                    id: 1,
                    name: '投资价值评估报告',
                    description: '基于DCF模型和相对估值的投资建议',
                    category: '投资专项',
                    frequency: '按需',
                    lastGenerated: '2024-07-25',
                    sections: ['估值分析', '成长性评估', '风险分析', '投资建议'],
                    estimatedTime: '12分钟',
                    format: ['PDF', 'PPT']
                },
                {
                    id: 2,
                    name: '股东回报分析报告',
                    description: 'ROE分解、股息政策和价值创造分析',
                    category: '投资专项',
                    frequency: '每季度',
                    lastGenerated: '2024-07-20',
                    sections: ['ROE分析', '股息分析', '价值创造', '同业对比'],
                    estimatedTime: '10分钟',
                    format: ['PDF', 'Excel']
                },
                {
                    id: 3,
                    name: '现金流量分析报告',
                    description: '现金流趋势和流动性风险分析',
                    category: '专项报告',
                    frequency: '按需',
                    lastGenerated: '2024-07-28',
                    sections: ['现金流概况', '流入分析', '流出分析', '风险预警'],
                    estimatedTime: '6分钟',
                    format: ['PDF', 'Excel']
                }
            ],
            credit: [
                {
                    id: 1,
                    name: '信用风险评估报告',
                    description: '偿债能力分析和信用评级建议',
                    category: '信贷专项',
                    frequency: '按需',
                    lastGenerated: '2024-07-25',
                    sections: ['偿债能力', '担保分析', '现金流预测', '信用评级'],
                    estimatedTime: '15分钟',
                    format: ['PDF', 'Word']
                },
                {
                    id: 2,
                    name: '贷后监控报告',
                    description: '持续监控借款人财务状况和风险变化',
                    category: '信贷专项',
                    frequency: '每月',
                    lastGenerated: '2024-07-29',
                    sections: ['财务监控', '合规检查', '风险预警', '建议措施'],
                    estimatedTime: '8分钟',
                    format: ['PDF', 'Excel']
                },
                {
                    id: 3,
                    name: '现金流量分析报告',
                    description: '现金流趋势和流动性风险分析',
                    category: '专项报告',
                    frequency: '按需',
                    lastGenerated: '2024-07-28',
                    sections: ['现金流概况', '流入分析', '流出分析', '风险预警'],
                    estimatedTime: '6分钟',
                    format: ['PDF', 'Excel']
                }
            ],
            management: [
                {
                    id: 1,
                    name: '月度财务分析报告',
                    description: '包含收入、成本、利润的全面月度分析',
                    category: '定期报告',
                    frequency: '每月',
                    lastGenerated: '2024-07-30',
                    sections: ['收入分析', '成本分析', '利润分析', '现金流分析'],
                    estimatedTime: '5分钟',
                    format: ['PDF', 'Excel', 'PPT']
                },
                {
                    id: 2,
                    name: '季度经营分析报告',
                    description: '深度经营指标分析和业绩回顾',
                    category: '定期报告',
                    frequency: '每季度',
                    lastGenerated: '2024-06-30',
                    sections: ['经营概况', '财务指标', '市场分析', '风险评估'],
                    estimatedTime: '8分钟',
                    format: ['PDF', 'PPT']
                },
                {
                    id: 3,
                    name: '预算执行分析报告',
                    description: '预算与实际对比分析和偏差原因',
                    category: '管理专项',
                    frequency: '每月',
                    lastGenerated: '2024-07-30',
                    sections: ['预算对比', '偏差分析', '原因解释', '改进建议'],
                    estimatedTime: '7分钟',
                    format: ['Excel', 'PPT']
                },
                {
                    id: 4,
                    name: '营运效率分析报告',
                    description: '资产周转率和运营流程效率分析',
                    category: '管理专项',
                    frequency: '每季度',
                    lastGenerated: '2024-07-15',
                    sections: ['周转率分析', '流程效率', '对标分析', '优化建议'],
                    estimatedTime: '10分钟',
                    format: ['PDF', 'Excel', 'PPT']
                },
                {
                    id: 5,
                    name: '现金流量分析报告',
                    description: '现金流趋势和流动性风险分析',
                    category: '专项报告',
                    frequency: '按需',
                    lastGenerated: '2024-07-28',
                    sections: ['现金流概况', '流入分析', '流出分析', '风险预警'],
                    estimatedTime: '6分钟',
                    format: ['PDF', 'Excel']
                }
            ],
            merger: [
                {
                    id: 1,
                    name: '财务尽调报告',
                    description: '目标公司财务状况深度调查分析',
                    category: '并购专项',
                    frequency: '按需',
                    lastGenerated: '2024-07-20',
                    sections: ['财务核查', '风险识别', '价值评估', '交易建议'],
                    estimatedTime: '20分钟',
                    format: ['PDF', 'Word']
                },
                {
                    id: 2,
                    name: '协同效应分析报告',
                    description: '并购后协同效应预测和实现路径',
                    category: '并购专项',
                    frequency: '按需',
                    lastGenerated: '2024-07-18',
                    sections: ['收入协同', '成本协同', '财务协同', '实施计划'],
                    estimatedTime: '15分钟',
                    format: ['PDF', 'PPT']
                },
                {
                    id: 3,
                    name: '现金流量分析报告',
                    description: '现金流趋势和流动性风险分析',
                    category: '专项报告',
                    frequency: '按需',
                    lastGenerated: '2024-07-28',
                    sections: ['现金流概况', '流入分析', '流出分析', '风险预警'],
                    estimatedTime: '6分钟',
                    format: ['PDF', 'Excel']
                }
            ]
        };

        return purposeSpecificTemplates[purpose] || [];
    };

    // 现金流预测数据
    const getCashFlowDataByPurpose = (purpose) => {
        const baseCashFlowData = [
            { period: '30天', amount: 5800000, trend: 'up', confidence: 92 },
            { period: '60天', amount: 3200000, trend: 'down', confidence: 85 },
            { period: '90天', amount: -1200000, trend: 'down', confidence: 78 }
        ];

        switch (purpose) {
            case 'investment':
                return [
                    { period: '1年', amount: 28000000, trend: 'up', confidence: 80, note: '自由现金流' },
                    { period: '3年', amount: 95000000, trend: 'up', confidence: 65, note: '累计自由现金流' },
                    { period: '5年', amount: 180000000, trend: 'up', confidence: 50, note: '投资回收期预测' }
                ];
            case 'credit':
                return baseCashFlowData.map(item => ({
                    ...item,
                    debtService: item.amount * 0.15, // 债务服务金额
                    coverage: item.amount > 0 ? (item.amount / (item.amount * 0.15)).toFixed(1) : '不适用'
                }));
            case 'management':
                return baseCashFlowData.map(item => ({
                    ...item,
                    budget: item.amount * 1.1, // 预算金额
                    variance: ((item.amount - item.amount * 1.1) / (item.amount * 1.1) * 100).toFixed(1) + '%'
                }));
            case 'merger':
                return [
                    { period: '并购前', amount: 35000000, trend: 'stable', confidence: 95, note: '基准现金流' },
                    { period: '并购后Y1', amount: 38000000, trend: 'up', confidence: 75, note: '协同效应初现' },
                    { period: '并购后Y3', amount: 45000000, trend: 'up', confidence: 60, note: '完全整合后' }
                ];
            default:
                return baseCashFlowData;
        }
    };

    // 风险预警数据
    const getRiskAlertsByPurpose = (purpose) => {
        const commonRisks = [
            {
                id: 1,
                type: '应收账款风险',
                level: 'medium',
                description: '超期应收账款占比达到28%，高于行业平均20%',
                impact: '中等',
                probability: '70%',
                recommendation: '加强应收账款催收，建立客户信用评级体系',
                date: '2024-07-30'
            }
        ];

        const purposeSpecificRisks = {
            investment: [
                {
                    id: 2,
                    type: '估值风险',
                    level: 'low',
                    description: '当前P/E 15.2倍，低于行业平均18倍，但需关注盈利增长可持续性',
                    impact: '中等',
                    probability: '45%',
                    recommendation: '密切跟踪核心业务指标和竞争态势变化',
                    date: '2024-07-29'
                },
                {
                    id: 3,
                    type: '成长性风险',
                    level: 'medium',
                    description: '收入增长率连续两季度下滑，市场竞争加剧',
                    impact: '较大',
                    probability: '60%',
                    recommendation: '评估管理层战略调整计划，考虑投资组合再平衡',
                    date: '2024-07-28'
                }
            ],
            credit: [
                {
                    id: 2,
                    type: '资金链风险',
                    level: 'high',
                    description: '90天后可能出现资金缺口1200万元',
                    impact: '严重',
                    probability: '85%',
                    recommendation: '建议提前安排银行授信或延长应付账款周期',
                    date: '2024-07-30'
                },
                {
                    id: 3,
                    type: '担保风险',
                    level: 'medium',
                    description: '对外担保余额2.5亿元，占净资产28%',
                    impact: '中等',
                    probability: '35%',
                    recommendation: '要求提供担保明细及被担保方财务状况',
                    date: '2024-07-29'
                }
            ],
            management: [
                {
                    id: 2,
                    type: '成本控制风险',
                    level: 'medium',
                    description: '原材料成本上涨15%，但产品提价幅度仅8%',
                    impact: '中等',
                    probability: '80%',
                    recommendation: '制定成本削减计划，寻求替代供应商',
                    date: '2024-07-29'
                },
                {
                    id: 3,
                    type: '预算偏差风险',
                    level: 'high',
                    description: '7月收入完成率仅85%，全年目标完成面临压力',
                    impact: '较大',
                    probability: '75%',
                    recommendation: '调整销售策略，加强市场开拓力度',
                    date: '2024-07-30'
                }
            ],
            merger: [
                {
                    id: 2,
                    type: '整合风险',
                    level: 'high',
                    description: '目标公司组织架构复杂，核心团队离职风险高',
                    impact: '严重',
                    probability: '60%',
                    recommendation: '制定人员保留计划，设计股权激励方案',
                    date: '2024-07-28'
                },
                {
                    id: 3,
                    type: '协同效应风险',
                    level: 'medium',
                    description: '预期成本协同1500万元，但实现难度较大',
                    impact: '中等',
                    probability: '50%',
                    recommendation: '细化协同计划，设置阶段性里程碑',
                    date: '2024-07-27'
                }
            ]
        };

        return [...commonRisks, ...purposeSpecificRisks[purpose]];
    };

    // 报告设置配置
    const [reportSettings, setReportSettings] = useState({
        // 通用设置
        general: {
            companyName: '示例公司',
            reportPeriod: 'month',
            currency: 'CNY',
            language: 'zh-CN',
            timezone: 'Asia/Shanghai'
        },
        // 内容设置
        content: {
            includeCharts: true,
            includeComparison: true,
            includeForecasting: true,
            detailLevel: 'standard', // basic, standard, detailed
            analysisDepth: 'comprehensive' // simple, standard, comprehensive
        },
        // 格式设置
        format: {
            outputFormat: 'PDF',
            pageSize: 'A4',
            orientation: 'portrait',
            includeWatermark: false,
            includeCoverPage: true
        },
        // 分发设置
        distribution: {
            autoSend: false,
            recipients: [],
            sendTime: '09:00',
            sendFrequency: 'manual' // manual, daily, weekly, monthly
        },
        // 目的特定设置
        purposeSpecific: {
            investment: {
                includeValuation: true,
                includePeerComparison: true,
                focusOnGrowth: true,
                includeESGFactors: false
            },
            credit: {
                includeRiskRating: true,
                includeCovenantTracking: true,
                stressTestScenarios: 3,
                includeCollateralAnalysis: true
            },
            management: {
                includeBudgetVariance: true,
                includeKPIDashboard: true,
                departmentBreakdown: true,
                includeActionItems: true
            },
            merger: {
                includeNormalizationAdjustments: true,
                includeQofEFindings: true,
                includeSynergiesAnalysis: true,
                includeIntegrationRisks: true
            }
        }
    });

    // 根据分析目的调整指标权重和展示优先级
    const getIndicatorsByPurpose = (purpose) => {
        switch (purpose) {
            case 'investment':
                return {
                    primary: [
                        { name: 'ROE', value: financialData.ratios.roe, format: 'percent', trend: 'up', importance: 'high' },
                        { name: 'ROA', value: financialData.ratios.roa, format: 'percent', trend: 'up', importance: 'high' },
                        { name: 'ROIC', value: financialData.ratios.roic, format: 'percent', trend: 'up', importance: 'high' },
                        { name: 'P/E', value: financialData.ratios.pe, format: 'number', trend: 'stable', importance: 'high' },
                        { name: 'PEG', value: financialData.ratios.peg, format: 'number', trend: 'down', importance: 'medium' },
                        { name: '收入增长率', value: financialData.ratios.revenueGrowthRate, format: 'percent', trend: 'up', importance: 'high' }
                    ],
                    secondary: [
                        { name: '自由现金流', value: financialData.ratios.freeCashFlow, format: 'currency', trend: 'up' },
                        { name: '销售净利率', value: financialData.ratios.netMargin, format: 'percent', trend: 'up' },
                        { name: '总资产周转率', value: financialData.ratios.totalAssetTurnover, format: 'number', trend: 'stable' }
                    ]
                };
            case 'credit':
                return {
                    primary: [
                        { name: '流动比率', value: financialData.ratios.currentRatio, format: 'number', trend: 'stable', importance: 'high' },
                        { name: '速动比率', value: financialData.ratios.quickRatio, format: 'number', trend: 'stable', importance: 'high' },
                        { name: '利息保障倍数', value: financialData.ratios.interestCoverageRatio, format: 'number', trend: 'up', importance: 'high' },
                        { name: '资产负债率', value: financialData.ratios.debtToAssetRatio, format: 'percent', trend: 'down', importance: 'high' },
                        { name: 'Z-Score', value: financialData.ratios.zScore, format: 'number', trend: 'up', importance: 'medium' },
                        { name: '现金流债务比', value: financialData.ratios.cashFlowToDebtRatio, format: 'number', trend: 'up', importance: 'high' }
                    ],
                    secondary: [
                        { name: '现金比率', value: financialData.ratios.cashRatio, format: 'number', trend: 'stable' },
                        { name: '产权比率', value: financialData.ratios.debtToEquityRatio, format: 'number', trend: 'down' },
                        { name: '经营现金流比率', value: financialData.ratios.operatingCashFlowRatio, format: 'number', trend: 'up' }
                    ]
                };
            case 'management':
                return {
                    primary: [
                        { name: '应收账款周转天数', value: financialData.ratios.receivablesDays, format: 'days', trend: 'down', importance: 'high' },
                        { name: '存货周转天数', value: financialData.ratios.inventoryDays, format: 'days', trend: 'down', importance: 'high' },
                        { name: '现金周转期', value: financialData.ratios.cashConversionCycle, format: 'days', trend: 'down', importance: 'high' },
                        { name: '总资产周转率', value: financialData.ratios.totalAssetTurnover, format: 'number', trend: 'up', importance: 'medium' },
                        { name: '成本费用利润率', value: financialData.ratios.costProfitRatio, format: 'percent', trend: 'up', importance: 'medium' },
                        { name: '毛利率', value: financialData.ratios.grossMargin, format: 'percent', trend: 'up', importance: 'high' }
                    ],
                    secondary: [
                        { name: '营业利润率', value: financialData.ratios.operatingMargin, format: 'percent', trend: 'up' },
                        { name: '固定资产周转率', value: financialData.ratios.fixedAssetTurnover, format: 'number', trend: 'up' },
                        { name: 'ROE', value: financialData.ratios.roe, format: 'percent', trend: 'up' }
                    ]
                };
            case 'merger':
                return {
                    primary: [
                        { name: '调整后ROE', value: financialData.ratios.roe * 0.95, format: 'percent', trend: 'stable', importance: 'high' },
                        { name: '资产质量评分', value: 8.2, format: 'score', trend: 'stable', importance: 'high' },
                        { name: '盈利质量评分', value: 7.8, format: 'score', trend: 'up', importance: 'high' },
                        { name: '或有负债风险', value: 0.02, format: 'percent', trend: 'down', importance: 'medium' },
                        { name: '协同效应潜力', value: 0.15, format: 'percent', trend: 'up', importance: 'medium' },
                        { name: 'F-Score', value: financialData.ratios.fScore, format: 'score', trend: 'up', importance: 'medium' }
                    ],
                    secondary: [
                        { name: '正常化EBITDA', value: financialData.basic.ebitda * 1.05, format: 'currency', trend: 'up' },
                        { name: '营运资本需求', value: financialData.basic.currentAssets - financialData.basic.currentLiabilities, format: 'currency', trend: 'stable' },
                        { name: '税务风险评分', value: 8.5, format: 'score', trend: 'stable' }
                    ]
                };
            default:
                return { primary: [], secondary: [] };
        }
    };

    // 分析模块配置（根据目的调整）
    const getAnalysisModules = (purpose) => {
        const baseModules = [
            {
                id: 'solvency',
                title: '偿债能力分析',
                icon: Shield,
                color: 'green',
                description: '评估企业偿还短期和长期债务的能力',
                metrics: ['流动比率', '速动比率', '资产负债率', '利息保障倍数'],
                score: 85,
                trend: 'stable'
            },
            {
                id: 'efficiency',
                title: '营运能力分析',
                icon: Activity,
                color: 'purple',
                description: '分析资产运营效率和管理水平',
                metrics: ['应收账款周转率', '存货周转率', '总资产周转率', '现金周转期'],
                score: 78,
                trend: 'up'
            },
            {
                id: 'profitability',
                title: '盈利能力分析',
                icon: TrendingUp,
                color: 'blue',
                description: '分析企业获利能力和盈利质量',
                metrics: ['毛利率', '净利率', 'ROE', 'ROA'],
                score: 82,
                trend: 'up'
            },
            {
                id: 'growth',
                title: '发展能力分析',
                icon: Growth,
                color: 'indigo',
                description: '评估企业未来扩张和增长的潜力',
                metrics: ['收入增长率', '利润增长率', '可持续增长率', '资产增长率'],
                score: 75,
                trend: 'up'
            },
            {
                id: 'Droplets',
                title: '现金流量分析',
                icon: Droplets,
                color: 'cyan',
                description: '评估企业创造和使用现金的能力',
                metrics: ['经营现金流', '自由现金流', '现金比率', '现金回款质量'],
                score: 80,
                trend: 'stable'
            }
        ];

        // 根据分析目的调整模块优先级和评分权重
        switch (purpose) {
            case 'investment':
                return [
                    { ...baseModules[2], score: 88, weight: 0.3 }, // 盈利能力
                    { ...baseModules[3], score: 85, weight: 0.25 }, // 发展能力
                    { ...baseModules[4], score: 82, weight: 0.2 }, // 现金流
                    { ...baseModules[1], score: 78, weight: 0.15 }, // 营运能力
                    { ...baseModules[0], score: 75, weight: 0.1 } // 偿债能力
                ];
            case 'credit':
                return [
                    { ...baseModules[0], score: 90, weight: 0.35 }, // 偿债能力
                    { ...baseModules[4], score: 88, weight: 0.3 }, // 现金流
                    { ...baseModules[2], score: 78, weight: 0.2 }, // 盈利能力
                    { ...baseModules[1], score: 75, weight: 0.1 }, // 营运能力
                    { ...baseModules[3], score: 72, weight: 0.05 } // 发展能力
                ];
            case 'management':
                return [
                    { ...baseModules[1], score: 85, weight: 0.3 }, // 营运能力
                    { ...baseModules[2], score: 82, weight: 0.25 }, // 盈利能力
                    { ...baseModules[4], score: 80, weight: 0.2 }, // 现金流
                    { ...baseModules[0], score: 78, weight: 0.15 }, // 偿债能力
                    { ...baseModules[3], score: 75, weight: 0.1 } // 发展能力
                ];
            case 'merger':
                return [
                    { ...baseModules[2], score: 85, weight: 0.25 }, // 盈利能力
                    { ...baseModules[0], score: 88, weight: 0.25 }, // 偿债能力
                    { ...baseModules[4], score: 82, weight: 0.2 }, // 现金流
                    { ...baseModules[1], score: 80, weight: 0.15 }, // 营运能力
                    { ...baseModules[3], score: 78, weight: 0.15 } // 发展能力
                ];
            default:
                return baseModules;
        }
    };

    // 杜邦分析组件
    const DupontAnalysis = ({ data }) => {
        const { roe, netMargin, assetTurnover, equityMultiplier } = data;

        return (
            <div className="bg-white rounded-lg shadow-lg p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center">
                    <BarChart3 className="w-5 h-5 mr-2 text-blue-600" />
                    杜邦分析体系
                </h3>

                <div className="space-y-6">
                    {/* ROE核心指标 */}
                    <div className="text-center">
                        <div className="bg-blue-50 border-2 border-blue-200 rounded-lg p-4">
                            <h4 className="text-sm font-medium text-blue-800 mb-1">净资产收益率 (ROE)</h4>
                            <div className="text-2xl font-bold text-blue-900">{(roe * 100).toFixed(1)}%</div>
                        </div>
                    </div>

                    {/* 分解公式 */}
                    <div className="flex items-center justify-center space-x-2 text-sm text-gray-600">
                        <span>ROE = 销售净利率 × 总资产周转率 × 权益乘数</span>
                    </div>

                    {/* 三大驱动因素 */}
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div className="bg-green-50 border border-green-200 rounded-lg p-4 text-center">
                            <h5 className="text-sm font-medium text-green-800 mb-2">销售净利率</h5>
                            <div className="text-xl font-bold text-green-900">{(netMargin * 100).toFixed(1)}%</div>
                            <p className="text-xs text-green-700 mt-1">盈利能力</p>
                        </div>

                        <div className="bg-purple-50 border border-purple-200 rounded-lg p-4 text-center">
                            <h5 className="text-sm font-medium text-purple-800 mb-2">总资产周转率</h5>
                            <div className="text-xl font-bold text-purple-900">{assetTurnover.toFixed(2)}</div>
                            <p className="text-xs text-purple-700 mt-1">运营效率</p>
                        </div>

                        <div className="bg-orange-50 border border-orange-200 rounded-lg p-4 text-center">
                            <h5 className="text-sm font-medium text-orange-800 mb-2">权益乘数</h5>
                            <div className="text-xl font-bold text-orange-900">{equityMultiplier.toFixed(2)}</div>
                            <p className="text-xs text-orange-700 mt-1">财务杠杆</p>
                        </div>
                    </div>

                    {/* 驱动分析 */}
                    <div className="bg-gray-50 rounded-lg p-4">
                        <h5 className="font-medium text-gray-900 mb-3">ROE驱动因子分析</h5>
                        <div className="space-y-2 text-sm">
                            <div className="flex justify-between">
                                <span>盈利能力贡献：</span>
                                <span className="font-medium text-green-600">+{(netMargin * 100).toFixed(1)}%</span>
                            </div>
                            <div className="flex justify-between">
                                <span>运营效率贡献：</span>
                                <span className="font-medium text-purple-600">×{assetTurnover.toFixed(2)}</span>
                            </div>
                            <div className="flex justify-between">
                                <span>财务杠杆贡献：</span>
                                <span className="font-medium text-orange-600">×{equityMultiplier.toFixed(2)}</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        );
    };

    // 指标格式化函数
    const formatValue = (value, format) => {
        switch (format) {
            case 'percent':
                return `${(value * 100).toFixed(1)}%`;
            case 'currency':
                return `¥${(value / 10000).toFixed(0)}万`;
            case 'number':
                return value.toFixed(2);
            case 'days':
                return `${value.toFixed(0)}天`;
            case 'score':
                return `${value.toFixed(1)}分`;
            default:
                return value.toString();
        }
    };

    // 获取趋势图标
    const getTrendIcon = (trend) => {
        switch (trend) {
            case 'up':
                return <TrendingUp className="w-4 h-4 text-green-600" />;
            case 'down':
                return <TrendingDown className="w-4 h-4 text-red-600" />;
            default:
                return <div className="w-4 h-4 bg-gray-400 rounded-full"></div>;
        }
    };

    // 获取重要性标识
    const getImportanceBadge = (importance) => {
        switch (importance) {
            case 'high':
                return <span className="px-2 py-1 bg-red-100 text-red-800 text-xs rounded-full">核心</span>;
            case 'medium':
                return <span className="px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded-full">重要</span>;
            default:
                return null;
        }
    };

    // 切换展开状态
    const toggleSection = (sectionId) => {
        setExpandedSections(prev => ({
            ...prev,
            [sectionId]: !prev[sectionId]
        }));
    };

    // 智能分析函数
    const generateIntelligentAnalysis = () => {
        setAnalysisProgress(0);
        const interval = setInterval(() => {
            setAnalysisProgress(prev => {
                if (prev >= 100) {
                    clearInterval(interval);
                    return 100;
                }
                return prev + 8;
            });
        }, 200);
    };


    // 自动生成报告函数
    const generateAutoReport = () => {
        let reportData, htmlContent, windowTitle;

        switch (analysisPurpose) {
            case 'investment':
                reportData = getInvestmentAnalysisReportData();
                htmlContent = generateInvestmentAnalysisReportHTML(reportData);
                windowTitle = '投资决策分析报告';
                break;
            case 'credit':
                reportData = getCreditAssessmentReportData();
                htmlContent = generateCreditAssessmentReportHTML(reportData);
                windowTitle = '信贷评估分析报告';
                break;
            case 'management':
                reportData = getManagementImprovementReportData();
                htmlContent = generateManagementImprovementReportHTML(reportData);
                windowTitle = '管理改进分析报告';
                break;
            case 'merger':
                reportData = getMergerDueDiligenceReportData();
                htmlContent = generateMergerDueDiligenceReportHTML(reportData);
                windowTitle = '并购尽调分析报告';
                break;
            default:
                alert('请先选择分析目的');
                return;
        }

        // 在新窗口中打开报告
        const reportWindow = window.open('', '_blank');
        reportWindow.document.write(htmlContent);
        reportWindow.document.close();
        reportWindow.document.title = windowTitle;
    };

    const getColorClasses = (color) => {
        const colorMap = {
            green: { bg: 'bg-green-50', border: 'border-green-200', text: 'text-green-600', button: 'bg-green-600 hover:bg-green-700' },
            blue: { bg: 'bg-blue-50', border: 'border-blue-200', text: 'text-blue-600', button: 'bg-blue-600 hover:bg-blue-700' },
            purple: { bg: 'bg-purple-50', border: 'border-purple-200', text: 'text-purple-600', button: 'bg-purple-600 hover:bg-purple-700' },
            orange: { bg: 'bg-orange-50', border: 'border-orange-200', text: 'text-orange-600', button: 'bg-orange-600 hover:bg-orange-700' },
            red: { bg: 'bg-red-50', border: 'border-red-200', text: 'text-red-600', button: 'bg-red-600 hover:bg-red-700' },
            indigo: { bg: 'bg-indigo-50', border: 'border-indigo-200', text: 'text-indigo-600', button: 'bg-indigo-600 hover:bg-indigo-700' },
            cyan: { bg: 'bg-cyan-50', border: 'border-cyan-200', text: 'text-cyan-600', button: 'bg-cyan-600 hover:bg-cyan-700' },
            yellow: { bg: 'bg-yellow-50', border: 'border-yellow-200', text: 'text-yellow-600', button: 'bg-yellow-600 hover:bg-yellow-700' }
        };
        return colorMap[color] || colorMap.blue;
    };

    // 情景分析数据
    const scenarioData = {
        optimistic: {
            name: '乐观情景',
            description: '市场需求增长20%，成本控制良好',
            revenue: { change: '+15%', amount: '1.38亿' },
            profit: { change: '+25%', amount: '3500万' },
            Droplets: { change: '+20%', amount: '6720万' },
            risks: '2个低风险项'
        },
        base: {
            name: '基准情景',
            description: '市场保持稳定，正常经营状况',
            revenue: { change: '+5%', amount: '1.26亿' },
            profit: { change: '+8%', amount: '3024万' },
            Droplets: { change: '+3%', amount: '5768万' },
            risks: '3个中等风险项'
        },
        pessimistic: {
            name: '悲观情景',
            description: '市场需求下降15%，成本上升',
            revenue: { change: '-8%', amount: '1.10亿' },
            profit: { change: '-15%', amount: '2380万' },
            Droplets: { change: '-12%', amount: '4928万' },
            risks: '5个高风险项'
        }
    };

    // 报告历史数据
    const reportHistory = [
        {
            id: 1,
            name: '2024年7月月度财务分析报告',
            type: '月度财务分析报告',
            generatedBy: '张三',
            generatedTime: '2024-07-30 10:30:00',
            status: 'completed',
            format: 'PDF',
            size: '2.5MB',
            downloads: 15,
            shares: 3
        },
        {
            id: 2,
            name: 'Q2季度经营分析报告',
            type: '季度经营分析报告',
            generatedBy: '李四',
            generatedTime: '2024-07-29 15:45:00',
            status: 'generating',
            format: 'PPT',
            size: '—',
            downloads: 0,
            shares: 0
        }
    ];

    const getRiskLevelColor = (level) => {
        switch (level) {
            case 'high': return 'bg-red-50 border-red-200 text-red-800';
            case 'medium': return 'bg-yellow-50 border-yellow-200 text-yellow-800';
            case 'low': return 'bg-green-50 border-green-200 text-green-800';
            default: return 'bg-gray-50 border-gray-200 text-gray-800';
        }
    };

    const getRiskLevelBadge = (level) => {
        switch (level) {
            case 'high': return 'bg-red-100 text-red-800';
            case 'medium': return 'bg-yellow-100 text-yellow-800';
            case 'low': return 'bg-green-100 text-green-800';
            default: return 'bg-gray-100 text-gray-800';
        }
    };

    const getStatusColor = (status) => {
        switch (status) {
            case 'completed': return 'bg-green-100 text-green-800';
            case 'generating': return 'bg-yellow-100 text-yellow-800';
            case 'failed': return 'bg-red-100 text-red-800';
            default: return 'bg-gray-100 text-gray-800';
        }
    };

    const getStatusText = (status) => {
        switch (status) {
            case 'completed': return '已完成';
            case 'generating': return '生成中';
            case 'failed': return '失败';
            default: return '未知';
        }
    };

    const handleSelectReport = (reportId) => {
        setSelectedReports(prev =>
            prev.includes(reportId)
                ? prev.filter(id => id !== reportId)
                : [...prev, reportId]
        );
    };

    return (
        <div className="min-h-screen bg-gray-50 p-6">
            {/* 页面标题 */}
            <div className="mb-8">
                <h1 className="text-3xl font-bold text-gray-900 mb-2">
                    智能财务分析
                </h1>
                <p className="text-gray-600">
                    基于AI的全方位财务分析、预测预警和报告生成平台
                </p>
            </div>

            {/* 分析目的选择器 */}
            <div className="mb-8">
                <div className="bg-white rounded-lg shadow-sm border p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">分析目的选择</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                        {Object.entries(analysisPurposes).map(([key, purpose]) => {
                            const IconComponent = purpose.icon;
                            const isSelected = analysisPurpose === key;
                            const colors = getColorClasses(purpose.color);

                            return (
                                <div
                                    key={key}
                                    className={`p-4 border-2 rounded-lg cursor-pointer transition-all ${isSelected
                                        ? `${colors.border} ${colors.bg}`
                                        : 'border-gray-200 hover:border-gray-300'
                                        }`}
                                    onClick={() => setAnalysisPurpose(key)}
                                >
                                    <div className="flex items-start space-x-3">
                                        <IconComponent className={`w-6 h-6 ${isSelected ? colors.text : 'text-gray-400'}`} />
                                        <div className="flex-1">
                                            <h4 className={`font-semibold ${isSelected ? colors.text : 'text-gray-900'}`}>
                                                {purpose.name}
                                            </h4>
                                            <p className="text-sm text-gray-600 mt-1">
                                                {purpose.description}
                                            </p>
                                            <div className="mt-3">
                                                <div className="text-xs text-gray-500 mb-1">关注重点：</div>
                                                <div className="flex flex-wrap gap-1">
                                                    {purpose.focusAreas.slice(0, 3).map((area, index) => (
                                                        <span
                                                            key={index}
                                                            className={`px-2 py-0.5 text-xs rounded ${isSelected ? 'bg-white bg-opacity-70' : 'bg-gray-100'
                                                                }`}
                                                        >
                                                            {area}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            </div>

            {/* 主导航标签 */}
            <div className="mb-8">
                <div className="border-b border-gray-200">
                    <nav className="-mb-px flex space-x-8">
                        {[
                            { id: 'analysis', name: '财务分析', icon: BarChart3 },
                            { id: 'prediction', name: '预测预警', icon: AlertTriangle },
                            { id: 'reports', name: '报告生成', icon: FileText },
                            { id: 'tools', name: '分析工具', icon: Calculator }
                        ].map((tab) => (
                            <button
                                key={tab.id}
                                onClick={() => setActiveMainTab(tab.id)}
                                className={`py-2 px-1 border-b-2 font-medium text-sm flex items-center ${activeMainTab === tab.id
                                    ? 'border-blue-500 text-blue-600'
                                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                                    }`}
                            >
                                <tab.icon className="w-4 h-4 mr-2" />
                                {tab.name}
                            </button>
                        ))}
                    </nav>
                </div>
            </div>

            {/* 财务分析模块 */}
            {activeMainTab === 'analysis' && (
                <div className="space-y-8">
                    {/* 当前分析目的提示 */}
                    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                        <div className="flex items-center">
                            <Info className="w-5 h-5 text-blue-600 mr-2" />
                            <div>
                                <p className="text-blue-900 font-medium">
                                    当前分析视角：{analysisPurposes[analysisPurpose].name}
                                </p>
                                <p className="text-blue-700 text-sm">
                                    {analysisPurposes[analysisPurpose].description}
                                </p>
                                <div className="mt-2 flex flex-wrap gap-2">
                                    <span className="text-xs text-blue-700">核心指标：</span>
                                    {analysisPurposes[analysisPurpose].primaryIndicators.map((indicator, index) => (
                                        <span key={index} className="px-2 py-0.5 bg-blue-100 text-blue-800 text-xs rounded">
                                            {indicator}
                                        </span>
                                    ))}
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* 核心指标概览 - 根据分析目的调整 */}
                    <div>
                        <h3 className="text-lg font-semibold text-gray-900 mb-6">核心指标概览</h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {getIndicatorsByPurpose(analysisPurpose).primary.map((indicator, index) => (
                                <div key={index} className="bg-white rounded-lg shadow-lg p-6 border-l-4 border-blue-500">
                                    <div className="flex items-center justify-between mb-2">
                                        <h4 className="text-sm font-medium text-gray-600">{indicator.name}</h4>
                                        <div className="flex items-center space-x-2">
                                            {getTrendIcon(indicator.trend)}
                                            {indicator.importance && getImportanceBadge(indicator.importance)}
                                        </div>
                                    </div>
                                    <div className="text-2xl font-bold text-gray-900 mb-1">
                                        {formatValue(indicator.value, indicator.format)}
                                    </div>
                                    <div className="text-xs text-gray-500">
                                        相比上期：{indicator.trend === 'up' ? '↗' : indicator.trend === 'down' ? '↘' : '→'}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* 辅助指标 */}
                    <div>
                        <button
                            onClick={() => toggleSection('secondary')}
                            className="flex items-center text-lg font-semibold text-gray-900 mb-4 hover:text-blue-600"
                        >
                            {expandedSections.secondary ? (
                                <ChevronDown className="w-5 h-5 mr-2" />
                            ) : (
                                <ChevronRight className="w-5 h-5 mr-2" />
                            )}
                            辅助分析指标
                        </button>

                        {expandedSections.secondary && (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                                {getIndicatorsByPurpose(analysisPurpose).secondary.map((indicator, index) => (
                                    <div key={index} className="bg-white rounded-lg shadow-sm p-4 border">
                                        <div className="flex items-center justify-between mb-1">
                                            <h5 className="text-sm font-medium text-gray-700">{indicator.name}</h5>
                                            {getTrendIcon(indicator.trend)}
                                        </div>
                                        <div className="text-lg font-bold text-gray-900">
                                            {formatValue(indicator.value, indicator.format)}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* 杜邦分析体系 */}
                    <DupontAnalysis data={financialData.ratios.dupont} />

                    {/* 专项分析模块 */}
                    <div>
                        <h3 className="text-lg font-semibold text-gray-900 mb-6">专项分析模块</h3>
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                            {getAnalysisModules(analysisPurpose).map((module) => {
                                const colors = getColorClasses(module.color);
                                const IconComponent = module.icon;

                                return (
                                    <div key={module.id} className="bg-white rounded-lg shadow-lg overflow-hidden">
                                        <div className={`${colors.bg} p-6 border-b`}>
                                            <div className="flex items-center justify-between mb-4">
                                                <div className="flex items-center">
                                                    <IconComponent className={`w-8 h-8 ${colors.text} mr-3`} />
                                                    <div>
                                                        <h4 className={`text-xl font-semibold ${colors.text}`}>
                                                            {module.title}
                                                        </h4>
                                                        {module.weight && (
                                                            <div className="text-sm text-gray-600">
                                                                权重：{(module.weight * 100).toFixed(0)}%
                                                            </div>
                                                        )}
                                                    </div>
                                                </div>
                                                <div className="text-right">
                                                    <div className={`text-2xl font-bold ${colors.text}`}>
                                                        {module.score}
                                                    </div>
                                                    <div className="text-sm text-gray-600">评分</div>
                                                </div>
                                            </div>
                                            <p className="text-gray-700">{module.description}</p>
                                        </div>

                                        <div className="p-6">
                                            <div className="mb-6">
                                                <h5 className="font-semibold text-gray-900 mb-3">核心指标</h5>
                                                <div className="grid grid-cols-2 gap-2">
                                                    {module.metrics.map((metric, index) => (
                                                        <div key={index} className={`p-2 ${colors.bg} rounded text-sm text-center`}>
                                                            {metric}
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>

                                            <div className="mb-6">
                                                <div className="flex justify-between items-center mb-2">
                                                    <span className="text-sm text-gray-600">综合得分</span>
                                                    <span className="text-sm font-medium">{module.score}/100</span>
                                                </div>
                                                <div className="w-full bg-gray-200 rounded-full h-2">
                                                    <div
                                                        className={`h-2 rounded-full ${colors.button}`}
                                                        style={{ width: `${module.score}%` }}
                                                    ></div>
                                                </div>
                                            </div>

                                            <div className="flex space-x-3">
                                                <button
                                                    onClick={() => {
                                                        setSelectedModule(module);
                                                        setShowDetailModal(true);
                                                    }}
                                                    className={`flex-1 ${colors.button} text-white py-2 px-4 rounded-lg font-medium hover:shadow-md transition-all duration-200 flex items-center justify-center`}
                                                >
                                                    <Eye className="w-4 h-4 mr-2" />
                                                    详细分析
                                                </button>
                                                <button className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50">
                                                    <Download className="w-4 h-4" />
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </div>

                    {/* 智能分析控制面板 */}
                    <div className="bg-white rounded-lg shadow-sm border p-6">
                        <div className="flex justify-between items-center mb-6">
                            <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                                <Brain className="h-6 w-6 mr-2 text-purple-600" />
                                AI智能财务诊断
                            </h3>
                            <div className="flex space-x-3">
                                <button
                                    onClick={generateIntelligentAnalysis}
                                    disabled={analysisProgress > 0 && analysisProgress < 100}
                                    className="px-6 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-50 flex items-center"
                                >
                                    {analysisProgress > 0 && analysisProgress < 100 ? (
                                        <>
                                            <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                                            分析中...
                                        </>
                                    ) : (
                                        <>
                                            <Zap className="h-4 w-4 mr-2" />
                                            开始智能诊断
                                        </>
                                    )}
                                </button>
                                <button className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 flex items-center">
                                    <Download className="h-4 w-4 mr-2" />
                                    导出报告
                                </button>
                            </div>
                        </div>

                        {/* 分析进度 */}
                        {analysisProgress > 0 && analysisProgress < 100 && (
                            <div className="mb-6">
                                <div className="flex justify-between items-center mb-2">
                                    <span className="text-sm text-gray-600">AI智能分析进度</span>
                                    <span className="text-sm text-gray-600">{analysisProgress}%</span>
                                </div>
                                <div className="w-full bg-gray-200 rounded-full h-2">
                                    <div
                                        className="bg-purple-600 h-2 rounded-full transition-all duration-300"
                                        style={{ width: `${analysisProgress}%` }}
                                    ></div>
                                </div>
                            </div>
                        )}

                        {/* 智能建议 */}
                        {analysisProgress === 100 && (
                            <div className="mt-6">
                                <h4 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
                                    <Zap className="w-5 h-5 mr-2 text-blue-600" />
                                    AI智能建议（基于{analysisPurposes[analysisPurpose].name}）
                                </h4>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    {analysisPurpose === 'investment' && (
                                        <>
                                            <div className="p-4 bg-blue-50 rounded-lg">
                                                <h5 className="font-medium text-blue-900 mb-2">投资亮点</h5>
                                                <ul className="space-y-1 text-sm text-blue-800">
                                                    <li>• ROE达到31.1%，远超行业平均15%</li>
                                                    <li>• 自由现金流稳定增长，质量较高</li>
                                                    <li>• PEG比率0.84，估值相对合理</li>
                                                    <li>• 营收连续5年正增长，趋势良好</li>
                                                </ul>
                                            </div>
                                            <div className="p-4 bg-yellow-50 rounded-lg">
                                                <h5 className="font-medium text-yellow-900 mb-2">投资风险</h5>
                                                <ul className="space-y-1 text-sm text-yellow-800">
                                                    <li>• 应收账款周转天数偏高，需关注回款</li>
                                                    <li>• 财务杠杆较高，抗风险能力有限</li>
                                                    <li>• 行业竞争加剧，毛利率承压</li>
                                                </ul>
                                            </div>
                                        </>
                                    )}

                                    {analysisPurpose === 'credit' && (
                                        <>
                                            <div className="p-4 bg-green-50 rounded-lg">
                                                <h5 className="font-medium text-green-900 mb-2">信贷优势</h5>
                                                <ul className="space-y-1 text-sm text-green-800">
                                                    <li>• 流动比率2.8，短期偿债能力强</li>
                                                    <li>• 利息保障倍数12.8，偿债安全性高</li>
                                                    <li>• Z-Score 2.85，破产风险较低</li>
                                                    <li>• 经营现金流稳定，资金实力较强</li>
                                                </ul>
                                            </div>
                                            <div className="p-4 bg-red-50 rounded-lg">
                                                <h5 className="font-medium text-red-900 mb-2">信贷风险</h5>
                                                <ul className="space-y-1 text-sm text-red-800">
                                                    <li>• 资产负债率40%，需控制新增负债</li>
                                                    <li>• 应收账款占比较高，存在坏账风险</li>
                                                    <li>• 固定资产占比大，变现能力有限</li>
                                                </ul>
                                            </div>
                                        </>
                                    )}

                                    {analysisPurpose === 'management' && (
                                        <>
                                            <div className="p-4 bg-purple-50 rounded-lg">
                                                <h5 className="font-medium text-purple-900 mb-2">管理优势</h5>
                                                <ul className="space-y-1 text-sm text-purple-800">
                                                    <li>• 总资产周转率0.8，资产利用效率良好</li>
                                                    <li>• 毛利率40%，产品盈利能力较强</li>
                                                    <li>• 成本费用控制良好，费用率稳定</li>
                                                </ul>
                                            </div>
                                            <div className="p-4 bg-orange-50 rounded-lg">
                                                <h5 className="font-medium text-orange-900 mb-2">改进机会</h5>
                                                <ul className="space-y-1 text-sm text-orange-800">
                                                    <li>• 现金周转期80天，可进一步优化</li>
                                                    <li>• 存货周转天数101天，库存管理待改善</li>
                                                    <li>• 应收账款管理需要加强</li>
                                                </ul>
                                            </div>
                                        </>
                                    )}

                                    {analysisPurpose === 'merger' && (
                                        <>
                                            <div className="p-4 bg-cyan-50 rounded-lg">
                                                <h5 className="font-medium text-cyan-900 mb-2">并购价值</h5>
                                                <ul className="space-y-1 text-sm text-cyan-800">
                                                    <li>• 财务报表质量较高，数据真实可靠</li>
                                                    <li>• 盈利模式清晰，收入来源稳定</li>
                                                    <li>• 协同效应潜力约15%，价值创造机会大</li>
                                                </ul>
                                            </div>
                                            <div className="p-4 bg-red-50 rounded-lg">
                                                <h5 className="font-medium text-red-900 mb-2">尽调重点</h5>
                                                <ul className="space-y-1 text-sm text-red-800">
                                                    <li>• 需重点核查应收账款真实性</li>
                                                    <li>• 关注或有负债和表外风险</li>
                                                    <li>• 评估关键客户依赖度风险</li>
                                                </ul>
                                            </div>
                                        </>
                                    )}
                                </div>
                            </div>
                        )}
                    </div>

                    {/* 趋势分析 */}
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        <div className="bg-white rounded-lg shadow-lg p-6">
                            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
                                <LineChart className="w-5 h-5 mr-2 text-blue-600" />
                                收入趋势分析
                            </h3>
                            <div className="h-64 bg-gray-50 rounded flex items-center justify-center">
                                <div className="text-center">
                                    <TrendingUp className="w-12 h-12 text-blue-500 mx-auto mb-2" />
                                    <p className="text-gray-500">收入呈稳定增长趋势</p>
                                    <p className="text-sm text-gray-400">近5期增长率：12.5%</p>
                                </div>
                            </div>
                        </div>

                        <div className="bg-white rounded-lg shadow-lg p-6">
                            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
                                <PieChart className="w-5 h-5 mr-2 text-green-600" />
                                成本结构分析
                            </h3>
                            <div className="h-64 bg-gray-50 rounded flex items-center justify-center">
                                <div className="text-center">
                                    <PieChart className="w-12 h-12 text-green-500 mx-auto mb-2" />
                                    <p className="text-gray-500">成本结构合理</p>
                                    <p className="text-sm text-gray-400">直接成本占比：60%</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* 预测预警模块 - 根据分析目的调整 */}
            {activeMainTab === 'prediction' && (
                <div className="space-y-8">
                    {/* 目的特定的预测预警配置 */}
                    {(() => {
                        const predictionConfig = getPredictionByPurpose(analysisPurpose);

                        return (
                            <>
                                {/* 预警概览 - 根据目的调整 */}
                                <div className="bg-white p-6 rounded-lg shadow-sm border">
                                    <div className="flex items-center justify-between mb-6">
                                        <div>
                                            <h2 className="text-xl font-semibold text-gray-900">{predictionConfig.title}</h2>
                                            <p className="text-gray-600 mt-1">{predictionConfig.description}</p>
                                        </div>
                                        <div className="text-right">
                                            <div className="text-sm text-gray-500">当前分析目的</div>
                                            <div className="text-lg font-semibold text-blue-600">
                                                {analysisPurposes[analysisPurpose].name}
                                            </div>
                                        </div>
                                    </div>

                                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                                        {predictionConfig.keyMetrics.map((metric, index) => {
                                            const colors = getColorClasses(metric.color);
                                            return (
                                                <div key={index} className="bg-white p-4 rounded-lg shadow-sm border">
                                                    <div className="flex items-center">
                                                        <div className={`w-12 h-12 ${colors.bg} rounded-lg flex items-center justify-center mr-4`}>
                                                            <AlertTriangle className={`w-6 h-6 ${colors.text}`} />
                                                        </div>
                                                        <div className="flex-1">
                                                            <p className="text-sm font-medium text-gray-600">{metric.name}</p>
                                                            <p className={`text-2xl font-bold ${colors.text}`}>{metric.score}</p>
                                                            <p className="text-xs text-gray-500 mt-1">{metric.description}</p>
                                                        </div>
                                                    </div>
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>

                                {/* 现金流预测 - 根据目的调整 */}
                                <div className="bg-white p-6 rounded-lg shadow-sm border">
                                    <div className="flex flex-col md:flex-row md:items-center md:justify-between mb-4">
                                        <h2 className="text-xl font-semibold text-gray-900">
                                            {analysisPurpose === 'investment' ? '投资回报预测模型' :
                                                analysisPurpose === 'credit' ? '偿债能力预测模型' :
                                                    analysisPurpose === 'management' ? '经营预算预测模型' :
                                                        '并购协同效应预测模型'}
                                        </h2>
                                        <div className="flex items-center space-x-4 mt-4 md:mt-0">
                                            <select
                                                value={selectedTimeRange}
                                                onChange={(e) => setSelectedTimeRange(e.target.value)}
                                                className="border border-gray-300 rounded-md px-3 py-2"
                                            >
                                                {analysisPurpose === 'investment' && (
                                                    <>
                                                        <option value="12">未来1年</option>
                                                        <option value="36">未来3年</option>
                                                        <option value="60">未来5年</option>
                                                    </>
                                                )}
                                                {analysisPurpose === 'credit' && (
                                                    <>
                                                        <option value="30">未来30天</option>
                                                        <option value="90">未来90天</option>
                                                        <option value="180">未来半年</option>
                                                    </>
                                                )}
                                                {analysisPurpose === 'management' && (
                                                    <>
                                                        <option value="30">本月剩余</option>
                                                        <option value="90">下季度</option>
                                                        <option value="365">本年剩余</option>
                                                    </>
                                                )}
                                                {analysisPurpose === 'merger' && (
                                                    <>
                                                        <option value="0">并购前基准</option>
                                                        <option value="12">并购后1年</option>
                                                        <option value="36">并购后3年</option>
                                                    </>
                                                )}
                                            </select>
                                            <button className="flex items-center px-3 py-2 border border-gray-300 rounded-md hover:bg-gray-50">
                                                <Settings className="w-4 h-4 mr-2" />
                                                模型设置
                                            </button>
                                        </div>
                                    </div>

                                    {/* 预测结果概览 */}
                                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                                        {getCashFlowDataByPurpose(analysisPurpose).map((item, index) => (
                                            <div key={index} className="p-4 border rounded-lg">
                                                <div className="flex items-center justify-between mb-2">
                                                    <span className="text-sm font-medium text-gray-600">{item.period}</span>
                                                    <div className="flex items-center">
                                                        {item.trend === 'up' ? (
                                                            <TrendingUp className="w-4 h-4 text-green-600" />
                                                        ) : item.trend === 'down' ? (
                                                            <TrendingDown className="w-4 h-4 text-red-600" />
                                                        ) : (
                                                            <div className="w-4 h-4 bg-gray-400 rounded-full"></div>
                                                        )}
                                                    </div>
                                                </div>
                                                <p className={`text-2xl font-bold ${item.amount >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                                                    {item.amount >= 0 ? '+' : ''}{(item.amount / 10000).toFixed(0)}万
                                                </p>
                                                <div className="flex items-center justify-between mt-2">
                                                    <span className="text-xs text-gray-500">置信度</span>
                                                    <span className="text-xs font-medium">{item.confidence}%</span>
                                                </div>
                                                <div className="w-full bg-gray-200 rounded-full h-1.5 mt-1">
                                                    <div
                                                        className="bg-blue-600 h-1.5 rounded-full"
                                                        style={{ width: `${item.confidence}%` }}
                                                    ></div>
                                                </div>
                                                {item.note && (
                                                    <div className="text-xs text-blue-600 mt-1">{item.note}</div>
                                                )}
                                                {item.debtService && (
                                                    <div className="text-xs text-gray-500 mt-1">
                                                        债务服务：{(item.debtService / 10000).toFixed(0)}万 | 覆盖率：{item.coverage}
                                                    </div>
                                                )}
                                                {item.variance && (
                                                    <div className="text-xs text-gray-500 mt-1">
                                                        预算偏差：{item.variance}
                                                    </div>
                                                )}
                                            </div>
                                        ))}
                                    </div>

                                    {/* 预测图表区域 */}
                                    <div className="h-80 bg-gray-50 rounded-lg flex items-center justify-center border-2 border-dashed border-gray-300">
                                        <div className="text-center">
                                            <LineChart className="w-12 h-12 text-gray-400 mx-auto mb-2" />
                                            <p className="text-gray-500 font-medium">
                                                {analysisPurpose === 'investment' ? '投资回报预测趋势图' :
                                                    analysisPurpose === 'credit' ? '偿债能力预测趋势图' :
                                                        analysisPurpose === 'management' ? '经营预算预测趋势图' :
                                                            '并购协同效应预测趋势图'}
                                            </p>
                                            <p className="text-sm text-gray-400 mt-1">
                                                基于{analysisPurposes[analysisPurpose].name}的专业预测模型
                                            </p>
                                        </div>
                                    </div>
                                </div>

                                {/* 风险预警详情 - 根据目的调整 */}
                                <div className="bg-white rounded-lg shadow-sm border">
                                    <div className="p-6 border-b">
                                        <div className="flex items-center justify-between">
                                            <h2 className="text-xl font-semibold text-gray-900">
                                                {analysisPurpose === 'investment' ? '投资风险预警' :
                                                    analysisPurpose === 'credit' ? '信贷风险预警' :
                                                        analysisPurpose === 'management' ? '经营管理风险预警' :
                                                            '并购风险预警'}
                                            </h2>
                                            <div className="flex items-center space-x-3">
                                                <button className="flex items-center px-3 py-2 border border-gray-300 rounded-md hover:bg-gray-50">
                                                    <Filter className="w-4 h-4 mr-2" />
                                                    筛选
                                                </button>
                                                <select className="border border-gray-300 rounded-md px-3 py-2">
                                                    <option>全部风险类型</option>
                                                    {analysisPurpose === 'investment' && (
                                                        <>
                                                            <option>估值风险</option>
                                                            <option>成长性风险</option>
                                                            <option>竞争风险</option>
                                                        </>
                                                    )}
                                                    {analysisPurpose === 'credit' && (
                                                        <>
                                                            <option>流动性风险</option>
                                                            <option>偿债风险</option>
                                                            <option>担保风险</option>
                                                        </>
                                                    )}
                                                    {analysisPurpose === 'management' && (
                                                        <>
                                                            <option>运营风险</option>
                                                            <option>成本风险</option>
                                                            <option>预算风险</option>
                                                        </>
                                                    )}
                                                    {analysisPurpose === 'merger' && (
                                                        <>
                                                            <option>整合风险</option>
                                                            <option>协同风险</option>
                                                            <option>估值风险</option>
                                                        </>
                                                    )}
                                                </select>
                                            </div>
                                        </div>
                                    </div>

                                    <div className="divide-y divide-gray-200">
                                        {getRiskAlertsByPurpose(analysisPurpose).map((alert) => (
                                            <div key={alert.id} className={`p-6 ${getRiskLevelColor(alert.level)} border-l-4`}>
                                                <div className="flex items-start justify-between">
                                                    <div className="flex-1">
                                                        <div className="flex items-center mb-2">
                                                            <h3 className="text-lg font-medium mr-3">{alert.type}</h3>
                                                            <span className={`px-2 py-1 rounded-full text-xs font-medium ${getRiskLevelBadge(alert.level)}`}>
                                                                {alert.level === 'high' ? '高风险' : alert.level === 'medium' ? '中风险' : '低风险'}
                                                            </span>
                                                            <span className="ml-3 text-sm text-gray-500">{alert.date}</span>
                                                        </div>
                                                        <p className="text-gray-700 mb-3">{alert.description}</p>
                                                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-3">
                                                            <div>
                                                                <span className="text-sm font-medium text-gray-600">影响程度: </span>
                                                                <span className="text-sm">{alert.impact}</span>
                                                            </div>
                                                            <div>
                                                                <span className="text-sm font-medium text-gray-600">发生概率: </span>
                                                                <span className="text-sm">{alert.probability}</span>
                                                            </div>
                                                        </div>
                                                        <div className="bg-blue-50 p-3 rounded-md">
                                                            <span className="text-sm font-medium text-blue-800">建议措施: </span>
                                                            <span className="text-sm text-blue-700">{alert.recommendation}</span>
                                                        </div>
                                                    </div>
                                                    <div className="ml-4 flex flex-col space-y-2">
                                                        <button className="px-3 py-1 bg-blue-600 text-white text-sm rounded hover:bg-blue-700">
                                                            处理
                                                        </button>
                                                        <button className="px-3 py-1 border border-gray-300 text-sm rounded hover:bg-gray-50">
                                                            详情
                                                        </button>
                                                    </div>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                {/* 情景分析 - 根据目的调整 */}
                                <div className="space-y-6">
                                    <div className="bg-white p-6 rounded-lg shadow-sm border">
                                        <h2 className="text-xl font-semibold mb-4">
                                            {analysisPurpose === 'investment' ? '投资情景分析' :
                                                analysisPurpose === 'credit' ? '信贷风险情景分析' :
                                                    analysisPurpose === 'management' ? '经营情景分析' :
                                                        '并购情景分析'}
                                        </h2>
                                        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                                            {Object.entries(predictionConfig.scenarios).map(([key, scenario]) => (
                                                <div
                                                    key={key}
                                                    className={`p-4 border-2 rounded-lg cursor-pointer transition-all ${selectedScenario === key
                                                        ? 'border-blue-500 bg-blue-50'
                                                        : 'border-gray-200 hover:border-gray-300'
                                                        }`}
                                                    onClick={() => setSelectedScenario(key)}
                                                >
                                                    <div className="flex items-center justify-between mb-2">
                                                        <h3 className="font-semibold">
                                                            {key === 'optimistic' ? '乐观情景' :
                                                                key === 'base' ? '基准情景' : '悲观情景'}
                                                        </h3>
                                                        <span className="text-sm text-gray-500">{scenario.probability}%</span>
                                                    </div>
                                                    <p className="text-sm text-gray-600 mb-3">{scenario.description}</p>
                                                    <div className="space-y-1">
                                                        <div className="text-sm">
                                                            <span className="font-medium">预期影响：</span>
                                                            <span className="text-gray-700">{scenario.impact}</span>
                                                        </div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>

                                        {/* 推荐措施 */}
                                        <div className="mt-6 bg-gray-50 rounded-lg p-4">
                                            <h4 className="font-medium text-gray-900 mb-3">推荐应对措施</h4>
                                            <ul className="space-y-2">
                                                {predictionConfig.recommendations.map((rec, index) => (
                                                    <li key={index} className="flex items-start">
                                                        <div className="w-2 h-2 bg-blue-600 rounded-full mt-2 mr-3 flex-shrink-0"></div>
                                                        <span className="text-sm text-gray-700">{rec}</span>
                                                    </li>
                                                ))}
                                            </ul>
                                        </div>
                                    </div>
                                </div>
                            </>
                        );
                    })()}
                </div>
            )}

            {/* 报告生成模块 - 根据分析目的调整 */}
            {activeMainTab === 'reports' && (
                <div className="space-y-8">
                    {/* 操作按钮 */}
                    <div className="flex justify-between items-center">
                        <div>
                            <p className="text-gray-600">
                                基于{analysisPurposes[analysisPurpose].name}的智能化报告生成和管理平台
                            </p>
                        </div>
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={generateAutoReport}
                                className="flex items-center px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
                            >
                                <Play className="w-4 h-4 mr-2" />
                                一键自动生成
                            </button>
                            <button
                                onClick={() => setShowReportSettingsModal(true)}
                                className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                            >
                                <Sliders className="w-4 h-4 mr-2" />
                                报告配置
                            </button>
                        </div>
                    </div>

                    {/* 目的特定提示 */}
                    <div className={`${getColorClasses(analysisPurposes[analysisPurpose].color).bg} border ${getColorClasses(analysisPurposes[analysisPurpose].color).border} rounded-lg p-4`}>
                        <div className="flex items-center">
                            <Info className={`w-5 h-5 ${getColorClasses(analysisPurposes[analysisPurpose].color).text} mr-2`} />
                            <div>
                                <p className={`${getColorClasses(analysisPurposes[analysisPurpose].color).text} font-medium`}>
                                    当前报告类型：{analysisPurposes[analysisPurpose].name}专用报告
                                </p>
                                <p className="text-gray-700 text-sm">
                                    报告内容和格式已针对{analysisPurposes[analysisPurpose].description}进行优化
                                </p>
                            </div>
                        </div>
                    </div>

                    {/* 报告模板 - 根据目的调整 */}
                    <div className="space-y-6">
                        {/* 筛选和搜索 */}
                        <div className="bg-white p-4 rounded-lg shadow-sm border">
                            <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
                                <div className="flex items-center space-x-4">
                                    <div className="relative">
                                        <Search className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
                                        <input
                                            type="text"
                                            placeholder={`搜索${analysisPurposes[analysisPurpose].name}报告模板...`}
                                            className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                        />
                                    </div>
                                    <select className="border border-gray-300 rounded-lg px-3 py-2">
                                        <option>全部分类</option>
                                        <option>定期报告</option>
                                        <option>专项报告</option>
                                        <option>{analysisPurpose === 'investment' ? '投资专项' :
                                            analysisPurpose === 'credit' ? '信贷专项' :
                                                analysisPurpose === 'management' ? '管理专项' : '并购专项'}</option>
                                    </select>
                                </div>
                                <div className="flex items-center space-x-2">
                                    <button className="flex items-center px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50">
                                        <Filter className="w-4 h-4 mr-2" />
                                        筛选
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* 模板列表 - 根据目的显示不同模板 */}
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {getReportTemplatesByPurpose(analysisPurpose).map((template) => (
                                <div key={template.id} className="bg-white rounded-lg shadow-sm border hover:shadow-md transition-shadow">
                                    <div className="p-6">
                                        <div className="flex items-start justify-between mb-4">
                                            <div className="flex-1">
                                                <h3 className="text-lg font-semibold text-gray-900 mb-2">{template.name}</h3>
                                                <p className="text-sm text-gray-600 mb-3">{template.description}</p>
                                                <div className="flex items-center space-x-4 text-sm text-gray-500">
                                                    <span className="flex items-center">
                                                        <Calendar className="w-4 h-4 mr-1" />
                                                        {template.frequency}
                                                    </span>
                                                    <span className="flex items-center">
                                                        <Clock className="w-4 h-4 mr-1" />
                                                        {template.estimatedTime}
                                                    </span>
                                                </div>
                                            </div>
                                            <span className={`px-2 py-1 text-xs rounded-full ${template.category.includes('专项')
                                                ? `${getColorClasses(analysisPurposes[analysisPurpose].color).bg} ${getColorClasses(analysisPurposes[analysisPurpose].color).text}`
                                                : 'bg-blue-100 text-blue-800'
                                                }`}>
                                                {template.category}
                                            </span>
                                        </div>

                                        <div className="mb-4">
                                            <h4 className="text-sm font-medium text-gray-700 mb-2">包含内容：</h4>
                                            <div className="flex flex-wrap gap-1">
                                                {template.sections.map((section, index) => (
                                                    <span key={index} className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded">
                                                        {section}
                                                    </span>
                                                ))}
                                            </div>
                                        </div>

                                        <div className="mb-4">
                                            <h4 className="text-sm font-medium text-gray-700 mb-2">支持格式：</h4>
                                            <div className="flex space-x-2">
                                                {template.format.map((format, index) => (
                                                    <span key={index} className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded">
                                                        {format}
                                                    </span>
                                                ))}
                                            </div>
                                        </div>

                                        <div className="text-xs text-gray-500 mb-4">
                                            最后生成：{template.lastGenerated}
                                        </div>

                                        <div className="flex space-x-2">
                                            <button
                                                className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 text-sm"
                                                onClick={() => {
                                                    // 根据模板类型和当前分析目的生成对应报告
                                                    if (template.category.includes('专项')) {
                                                        generateAutoReport(); // 使用目的特定的报告
                                                    } else {
                                                        // 通用报告的处理逻辑
                                                        generateAutoReport();
                                                    }
                                                }}
                                            >
                                                立即生成
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* 报告历史 */}
                    <div className="space-y-6">
                        <h3 className="text-lg font-semibold text-gray-900">报告历史</h3>

                        {/* 操作工具栏 */}
                        <div className="bg-white p-4 rounded-lg shadow-sm border">
                            <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
                                <div className="flex items-center space-x-4">
                                    <div className="relative">
                                        <Search className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
                                        <input
                                            type="text"
                                            placeholder="搜索报告..."
                                            className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                        />
                                    </div>
                                    <select className="border border-gray-300 rounded-lg px-3 py-2">
                                        <option>全部状态</option>
                                        <option>已完成</option>
                                        <option>生成中</option>
                                        <option>失败</option>
                                    </select>
                                    <select className="border border-gray-300 rounded-lg px-3 py-2">
                                        <option>最近7天</option>
                                        <option>最近30天</option>
                                        <option>最近3个月</option>
                                        <option>全部时间</option>
                                    </select>
                                </div>
                                {selectedReports.length > 0 && (
                                    <div className="flex items-center space-x-2">
                                        <span className="text-sm text-gray-600">已选择 {selectedReports.length} 项</span>
                                        <button className="px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm">
                                            批量下载
                                        </button>
                                        <button className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm">
                                            批量删除
                                        </button>
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* 报告列表 */}
                        <div className="bg-white rounded-lg shadow-sm border">
                            <div className="overflow-x-auto">
                                <table className="min-w-full divide-y divide-gray-200">
                                    <thead className="bg-gray-50">
                                        <tr>
                                            <th className="px-6 py-3 text-left">
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    onChange={(e) => {
                                                        if (e.target.checked) {
                                                            setSelectedReports(reportHistory.map(r => r.id));
                                                        } else {
                                                            setSelectedReports([]);
                                                        }
                                                    }}
                                                />
                                            </th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                                报告名称
                                            </th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                                生成者
                                            </th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                                生成时间
                                            </th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                                状态
                                            </th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                                格式/大小
                                            </th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                                统计
                                            </th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                                操作
                                            </th>
                                        </tr>
                                    </thead>
                                    <tbody className="bg-white divide-y divide-gray-200">
                                        {reportHistory.map((report) => (
                                            <tr key={report.id} className="hover:bg-gray-50">
                                                <td className="px-6 py-4">
                                                    <input
                                                        type="checkbox"
                                                        className="rounded border-gray-300"
                                                        checked={selectedReports.includes(report.id)}
                                                        onChange={() => handleSelectReport(report.id)}
                                                    />
                                                </td>
                                                <td className="px-6 py-4">
                                                    <div>
                                                        <div className="text-sm font-medium text-gray-900">{report.name}</div>
                                                        <div className="text-sm text-gray-500">{report.type}</div>
                                                    </div>
                                                </td>
                                                <td className="px-6 py-4">
                                                    <div className="flex items-center">
                                                        <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mr-3">
                                                            <User className="w-4 h-4 text-blue-600" />
                                                        </div>
                                                        <div className="text-sm text-gray-900">{report.generatedBy}</div>
                                                    </div>
                                                </td>
                                                <td className="px-6 py-4 text-sm text-gray-900">
                                                    {report.generatedTime}
                                                </td>
                                                <td className="px-6 py-4">
                                                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(report.status)}`}>
                                                        {getStatusText(report.status)}
                                                    </span>
                                                </td>
                                                <td className="px-6 py-4 text-sm text-gray-900">
                                                    <div>{report.format}</div>
                                                    <div className="text-xs text-gray-500">{report.size}</div>
                                                </td>
                                                <td className="px-6 py-4 text-sm text-gray-900">
                                                    <div>下载: {report.downloads}次</div>
                                                    <div className="text-xs text-gray-500">分享: {report.shares}次</div>
                                                </td>
                                                <td className="px-6 py-4">
                                                    <div className="flex items-center space-x-2">
                                                        {report.status === 'completed' && (
                                                            <>
                                                                <button className="text-blue-600 hover:text-blue-900">
                                                                    <Download className="w-4 h-4" />
                                                                </button>
                                                                <button className="text-green-600 hover:text-green-900">
                                                                    <Eye className="w-4 h-4" />
                                                                </button>
                                                                <button className="text-purple-600 hover:text-purple-900">
                                                                    <Share2 className="w-4 h-4" />
                                                                </button>
                                                            </>
                                                        )}
                                                        <button className="text-gray-600 hover:text-gray-900">
                                                            <Edit className="w-4 h-4" />
                                                        </button>
                                                        <button className="text-red-600 hover:text-red-900">
                                                            <Trash2 className="w-4 h-4" />
                                                        </button>
                                                    </div>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>

                    {/* 分发管理 */}
                    <div className="space-y-6">
                        <h3 className="text-lg font-semibold text-gray-900">分发管理</h3>

                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                            {/* 分发渠道配置 */}
                            <div className="bg-white p-6 rounded-lg shadow-sm border">
                                <h4 className="text-lg font-semibold mb-4">分发渠道配置</h4>
                                <div className="space-y-4">
                                    <div className="flex items-center justify-between p-3 border rounded-lg">
                                        <div className="flex items-center">
                                            <Mail className="w-5 h-5 text-blue-600 mr-3" />
                                            <div>
                                                <p className="font-medium">邮件分发</p>
                                                <p className="text-sm text-gray-600">自动发送到指定邮箱</p>
                                            </div>
                                        </div>
                                        <div className="flex items-center space-x-2">
                                            <span className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded">已启用</span>
                                            <button className="text-gray-400 hover:text-gray-600">
                                                <Settings className="w-4 h-4" />
                                            </button>
                                        </div>
                                    </div>

                                    <div className="flex items-center justify-between p-3 border rounded-lg">
                                        <div className="flex items-center">
                                            <MessageSquare className="w-5 h-5 text-green-600 mr-3" />
                                            <div>
                                                <p className="font-medium">企业微信</p>
                                                <p className="text-sm text-gray-600">推送到企业微信群</p>
                                            </div>
                                        </div>
                                        <div className="flex items-center space-x-2">
                                            <span className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded">已启用</span>
                                            <button className="text-gray-400 hover:text-gray-600">
                                                <Settings className="w-4 h-4" />
                                            </button>
                                        </div>
                                    </div>

                                    <div className="flex items-center justify-between p-3 border rounded-lg opacity-50">
                                        <div className="flex items-center">
                                            <Smartphone className="w-5 h-5 text-orange-600 mr-3" />
                                            <div>
                                                <p className="font-medium">短信通知</p>
                                                <p className="text-sm text-gray-600">重要报告短信提醒</p>
                                            </div>
                                        </div>
                                        <div className="flex items-center space-x-2">
                                            <span className="px-2 py-1 bg-gray-100 text-gray-800 text-xs rounded">未启用</span>
                                            <button className="text-gray-400 hover:text-gray-600">
                                                <Settings className="w-4 h-4" />
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* 订阅管理 */}
                            <div className="bg-white p-6 rounded-lg shadow-sm border">
                                <h4 className="text-lg font-semibold mb-4">订阅管理</h4>
                                <div className="space-y-3">
                                    <div className="flex items-center justify-between p-3 border rounded-lg">
                                        <div>
                                            <p className="font-medium">张三 (CEO)</p>
                                            <p className="text-sm text-gray-600">zhang.san@company.com</p>
                                        </div>
                                        <div className="text-sm text-gray-500">
                                            订阅3个报告
                                        </div>
                                    </div>

                                    <div className="flex items-center justify-between p-3 border rounded-lg">
                                        <div>
                                            <p className="font-medium">李四 (CFO)</p>
                                            <p className="text-sm text-gray-600">li.si@company.com</p>
                                        </div>
                                        <div className="text-sm text-gray-500">
                                            订阅5个报告
                                        </div>
                                    </div>

                                    <div className="flex items-center justify-between p-3 border rounded-lg">
                                        <div>
                                            <p className="font-medium">王五 (财务总监)</p>
                                            <p className="text-sm text-gray-600">wang.wu@company.com</p>
                                        </div>
                                        <div className="text-sm text-gray-500">
                                            订阅2个报告
                                        </div>
                                    </div>

                                    <button className="w-full mt-4 border border-gray-300 text-gray-700 py-2 rounded-md hover:bg-gray-50">
                                        + 添加订阅用户
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* 分析工具模块 - 使用独立组件 */}
            {activeMainTab === 'tools' && (
                <AnalysisToolsModule />
            )}

            {/* 详情模态框 */}
            {showDetailModal && selectedModule && (
                <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-lg max-w-4xl w-full max-h-screen overflow-hidden flex flex-col">
                        <div className="p-6 border-b">
                            <div className="flex items-center justify-between">
                                <h3 className="text-xl font-semibold text-gray-900">
                                    {selectedModule.title} - 详细分析
                                </h3>
                                <button
                                    onClick={() => setShowDetailModal(false)}
                                    className="text-gray-400 hover:text-gray-600"
                                >
                                    <X className="h-6 w-6" />
                                </button>
                            </div>
                        </div>
                        <div className="flex-1 overflow-y-auto p-6">
                            <p className="text-gray-600">详细分析内容将在此处显示...</p>
                        </div>
                    </div>
                </div>
            )}

            {/* 报告配置模态框 */}
            {showReportSettingsModal && (
                <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-lg p-6 w-full max-w-4xl max-h-screen overflow-y-auto">
                        <div className="flex items-center justify-between mb-6">
                            <h2 className="text-xl font-semibold">报告配置与自定义设置</h2>
                            <button
                                onClick={() => setShowReportSettingsModal(false)}
                                className="text-gray-400 hover:text-gray-600"
                            >
                                <X className="w-6 h-6" />
                            </button>
                        </div>

                        <div className="space-y-8">
                            {/* 通用设置 */}
                            <div className="space-y-6">
                                <h3 className="text-lg font-semibold text-gray-900 border-b pb-2">通用设置</h3>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">公司名称</label>
                                        <input
                                            type="text"
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.general.companyName}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                general: { ...reportSettings.general, companyName: e.target.value }
                                            })}
                                        />
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">报告周期</label>
                                        <select
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.general.reportPeriod}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                general: { ...reportSettings.general, reportPeriod: e.target.value }
                                            })}
                                        >
                                            <option value="week">周报</option>
                                            <option value="month">月报</option>
                                            <option value="quarter">季报</option>
                                            <option value="year">年报</option>
                                        </select>
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">币种</label>
                                        <select
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.general.currency}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                general: { ...reportSettings.general, currency: e.target.value }
                                            })}
                                        >
                                            <option value="CNY">人民币 (CNY)</option>
                                            <option value="USD">美元 (USD)</option>
                                            <option value="EUR">欧元 (EUR)</option>
                                        </select>
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">语言</label>
                                        <select
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.general.language}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                general: { ...reportSettings.general, language: e.target.value }
                                            })}
                                        >
                                            <option value="zh-CN">中文</option>
                                            <option value="en-US">English</option>
                                        </select>
                                    </div>
                                </div>
                            </div>

                            {/* 内容设置 */}
                            <div className="space-y-6">
                                <h3 className="text-lg font-semibold text-gray-900 border-b pb-2">内容设置</h3>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    <div className="space-y-4">
                                        <div className="flex items-center justify-between">
                                            <label className="text-sm font-medium text-gray-700">包含图表</label>
                                            <input
                                                type="checkbox"
                                                className="rounded border-gray-300"
                                                checked={reportSettings.content.includeCharts}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    content: { ...reportSettings.content, includeCharts: e.target.checked }
                                                })}
                                            />
                                        </div>

                                        <div className="flex items-center justify-between">
                                            <label className="text-sm font-medium text-gray-700">包含对比分析</label>
                                            <input
                                                type="checkbox"
                                                className="rounded border-gray-300"
                                                checked={reportSettings.content.includeComparison}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    content: { ...reportSettings.content, includeComparison: e.target.checked }
                                                })}
                                            />
                                        </div>

                                        <div className="flex items-center justify-between">
                                            <label className="text-sm font-medium text-gray-700">包含预测分析</label>
                                            <input
                                                type="checkbox"
                                                className="rounded border-gray-300"
                                                checked={reportSettings.content.includeForecasting}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    content: { ...reportSettings.content, includeForecasting: e.target.checked }
                                                })}
                                            />
                                        </div>
                                    </div>

                                    <div className="space-y-4">
                                        <div>
                                            <label className="block text-sm font-medium text-gray-700 mb-2">详细程度</label>
                                            <select
                                                className="w-full border border-gray-300 rounded-md px-3 py-2"
                                                value={reportSettings.content.detailLevel}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    content: { ...reportSettings.content, detailLevel: e.target.value }
                                                })}
                                            >
                                                <option value="basic">基础</option>
                                                <option value="standard">标准</option>
                                                <option value="detailed">详细</option>
                                            </select>
                                        </div>

                                        <div>
                                            <label className="block text-sm font-medium text-gray-700 mb-2">分析深度</label>
                                            <select
                                                className="w-full border border-gray-300 rounded-md px-3 py-2"
                                                value={reportSettings.content.analysisDepth}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    content: { ...reportSettings.content, analysisDepth: e.target.value }
                                                })}
                                            >
                                                <option value="simple">简单</option>
                                                <option value="standard">标准</option>
                                                <option value="comprehensive">全面</option>
                                            </select>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* 格式设置 */}
                            <div className="space-y-6">
                                <h3 className="text-lg font-semibold text-gray-900 border-b pb-2">格式设置</h3>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">输出格式</label>
                                        <select
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.format.outputFormat}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                format: { ...reportSettings.format, outputFormat: e.target.value }
                                            })}
                                        >
                                            <option value="PDF">PDF</option>
                                            <option value="Word">Word</option>
                                            <option value="Excel">Excel</option>
                                            <option value="PPT">PowerPoint</option>
                                        </select>
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">页面大小</label>
                                        <select
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.format.pageSize}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                format: { ...reportSettings.format, pageSize: e.target.value }
                                            })}
                                        >
                                            <option value="A4">A4</option>
                                            <option value="A3">A3</option>
                                            <option value="Letter">Letter</option>
                                        </select>
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">页面方向</label>
                                        <select
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.format.orientation}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                format: { ...reportSettings.format, orientation: e.target.value }
                                            })}
                                        >
                                            <option value="portrait">纵向</option>
                                            <option value="landscape">横向</option>
                                        </select>
                                    </div>

                                    <div className="space-y-4">
                                        <div className="flex items-center justify-between">
                                            <label className="text-sm font-medium text-gray-700">包含水印</label>
                                            <input
                                                type="checkbox"
                                                className="rounded border-gray-300"
                                                checked={reportSettings.format.includeWatermark}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    format: { ...reportSettings.format, includeWatermark: e.target.checked }
                                                })}
                                            />
                                        </div>

                                        <div className="flex items-center justify-between">
                                            <label className="text-sm font-medium text-gray-700">包含封面页</label>
                                            <input
                                                type="checkbox"
                                                className="rounded border-gray-300"
                                                checked={reportSettings.format.includeCoverPage}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    format: { ...reportSettings.format, includeCoverPage: e.target.checked }
                                                })}
                                            />
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* 分发设置 */}
                            <div className="space-y-6">
                                <h3 className="text-lg font-semibold text-gray-900 border-b pb-2">分发设置</h3>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    <div className="space-y-4">
                                        <div className="flex items-center justify-between">
                                            <label className="text-sm font-medium text-gray-700">自动发送</label>
                                            <input
                                                type="checkbox"
                                                className="rounded border-gray-300"
                                                checked={reportSettings.distribution.autoSend}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    distribution: { ...reportSettings.distribution, autoSend: e.target.checked }
                                                })}
                                            />
                                        </div>

                                        <div>
                                            <label className="block text-sm font-medium text-gray-700 mb-2">发送时间</label>
                                            <input
                                                type="time"
                                                className="w-full border border-gray-300 rounded-md px-3 py-2"
                                                value={reportSettings.distribution.sendTime}
                                                onChange={(e) => setReportSettings({
                                                    ...reportSettings,
                                                    distribution: { ...reportSettings.distribution, sendTime: e.target.value }
                                                })}
                                            />
                                        </div>
                                    </div>

                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">发送频率</label>
                                        <select
                                            className="w-full border border-gray-300 rounded-md px-3 py-2"
                                            value={reportSettings.distribution.sendFrequency}
                                            onChange={(e) => setReportSettings({
                                                ...reportSettings,
                                                distribution: { ...reportSettings.distribution, sendFrequency: e.target.value }
                                            })}
                                        >
                                            <option value="manual">手动</option>
                                            <option value="daily">每日</option>
                                            <option value="weekly">每周</option>
                                            <option value="monthly">每月</option>
                                        </select>
                                    </div>
                                </div>
                            </div>

                            {/* 目的特定设置 */}
                            <div className="space-y-6">
                                <h3 className="text-lg font-semibold text-gray-900 border-b pb-2">
                                    {analysisPurposes[analysisPurpose].name}专用设置
                                </h3>

                                {analysisPurpose === 'investment' && (
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                        <div className="space-y-4">
                                            <div className="flex items-center justify-between">
                                                <label className="text-sm font-medium text-gray-700">包含估值分析</label>
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    checked={reportSettings.purposeSpecific.investment.includeValuation}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            investment: { ...reportSettings.purposeSpecific.investment, includeValuation: e.target.checked }
                                                        }
                                                    })}
                                                />
                                            </div>

                                            <div className="flex items-center justify-between">
                                                <label className="text-sm font-medium text-gray-700">包含同业对比</label>
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    checked={reportSettings.purposeSpecific.investment.includePeerComparison}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            investment: { ...reportSettings.purposeSpecific.investment, includePeerComparison: e.target.checked }
                                                        }
                                                    })}
                                                />
                                            </div>
                                        </div>

                                        <div className="space-y-4">
                                            <div className="flex items-center justify-between">
                                                <label className="text-sm font-medium text-gray-700">重点关注成长性</label>
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    checked={reportSettings.purposeSpecific.investment.focusOnGrowth}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            investment: { ...reportSettings.purposeSpecific.investment, focusOnGrowth: e.target.checked }
                                                        }
                                                    })}
                                                />
                                            </div>

                                            <div className="flex items-center justify-between">
                                                <label className="text-sm font-medium text-gray-700">包含ESG因素</label>
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    checked={reportSettings.purposeSpecific.investment.includeESGFactors}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            investment: { ...reportSettings.purposeSpecific.investment, includeESGFactors: e.target.checked }
                                                        }
                                                    })}
                                                />
                                            </div>
                                        </div>
                                    </div>
                                )}

                                {analysisPurpose === 'credit' && (
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                        <div className="space-y-4">
                                            <div className="flex items-center justify-between">
                                                <label className="text-sm font-medium text-gray-700">包含风险评级</label>
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    checked={reportSettings.purposeSpecific.credit.includeRiskRating}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            credit: { ...reportSettings.purposeSpecific.credit, includeRiskRating: e.target.checked }
                                                        }
                                                    })}
                                                />
                                            </div>

                                            <div className="flex items-center justify-between">
                                                <label className="text-sm font-medium text-gray-700">包含担保分析</label>
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    checked={reportSettings.purposeSpecific.credit.includeCollateralAnalysis}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            credit: { ...reportSettings.purposeSpecific.credit, includeCollateralAnalysis: e.target.checked }
                                                        }
                                                    })}
                                                />
                                            </div>
                                        </div>

                                        <div className="space-y-4">
                                            <div className="flex items-center justify-between">
                                                <label className="text-sm font-medium text-gray-700">包含合约跟踪</label>
                                                <input
                                                    type="checkbox"
                                                    className="rounded border-gray-300"
                                                    checked={reportSettings.purposeSpecific.credit.includeCovenantTracking}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            credit: { ...reportSettings.purposeSpecific.credit, includeCovenantTracking: e.target.checked }
                                                        }
                                                    })}
                                                />
                                            </div>

                                            <div>
                                                <label className="block text-sm font-medium text-gray-700 mb-2">压力测试情景数</label>
                                                <select
                                                    className="w-full border border-gray-300 rounded-md px-3 py-2"
                                                    value={reportSettings.purposeSpecific.credit.stressTestScenarios}
                                                    onChange={(e) => setReportSettings({
                                                        ...reportSettings,
                                                        purposeSpecific: {
                                                            ...reportSettings.purposeSpecific,
                                                            credit: { ...reportSettings.purposeSpecific.credit, stressTestScenarios: parseInt(e.target.value) }
                                                        }
                                                    })}
                                                >
                                                    <option value={1}>1个</option>
                                                    <option value={3}>3个</option>
                                                    <option value={5}>5个</option>
                                                </select>
                                            </div>
                                        </div>
                                    </div>
                                )}

                                {/* 其他目的的特定设置可以在这里添加 */}
                            </div>

                            {/* 保存按钮 */}
                            <div className="flex justify-end space-x-4 pt-6 border-t">
                                <button
                                    onClick={() => setShowReportSettingsModal(false)}
                                    className="px-6 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                                >
                                    取消
                                </button>
                                <button className="px-6 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700">
                                    保存为模板
                                </button>
                                <button className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
                                    保存并应用
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* 报告页面 */}
            {showReportPage && (
                <div className="fixed inset-0 bg-white z-50">
                    <div className="h-full flex flex-col">
                        {/* 页面头部 - 返回按钮 */}
                        <div className="bg-white border-b px-6 py-4 flex items-center">
                            <button
                                onClick={() => {
                                    setShowReportPage(false);
                                    setCurrentReportType(null);
                                    setReportHTML('');
                                }}
                                className="flex items-center text-gray-600 hover:text-gray-900 mr-4"
                            >
                                <ArrowLeft className="w-5 h-5 mr-2" />
                                返回分析系统
                            </button>
                            <h1 className="text-xl font-semibold">
                                {analysisPurposes[currentReportType]?.name}报告
                            </h1>
                        </div>

                        {/* 报告内容 */}
                        <div className="flex-1 overflow-auto">
                            <div
                                dangerouslySetInnerHTML={{ __html: reportHTML }}
                                className="h-full"
                            />
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default FinancialAnalysisSystem;