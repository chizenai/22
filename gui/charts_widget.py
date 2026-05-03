import sys
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QDateEdit, QGroupBox, QTabWidget, QSplitter,
    QGridLayout
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
import matplotlib.pyplot as plt
from matplotlib import font_manager
from core.database import db_manager

# 配置中文字体 - Windows系统
def configure_chinese_font():
    # 优先尝试的中文字体列表
    chinese_fonts = [
        'Microsoft YaHei',  # 微软雅黑
        'SimHei',            # 黑体
        'SimSun',            # 宋体
        'KaiTi',             # 楷体
        'FangSong',          # 仿宋
        'Arial Unicode MS',
        'DejaVu Sans'
    ]
    
    # 查找系统中可用的中文字体
    available_fonts = {f.name for f in font_manager.fontManager.ttflist}
    
    # 找到第一个可用的中文字体
    selected_font = None
    for font in chinese_fonts:
        if font in available_fonts:
            selected_font = font
            break
    
    # 如果没有找到，尝试使用系统默认字体
    if not selected_font:
        selected_font = 'sans-serif'
    
    # 设置字体参数
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['font.sans-serif'] = [selected_font] + chinese_fonts
    plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
    
    # 设置默认字体大小
    plt.rcParams['font.size'] = 10
    
    return selected_font

# 配置字体
CHINESE_FONT = configure_chinese_font()

class ChartsCanvas(FigureCanvas):
    def __init__(self, parent=None, width=10, height=8, dpi=100):
        # 创建Figure前确保字体已配置
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        
        # 显式设置Figure的字体
        self.fig.set_facecolor('#f5f5f5')
        
        super().__init__(self.fig)
        self.setParent(parent)

class ChartsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.refresh_data()
    
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # 顶部工具栏
        toolbar_group = QGroupBox("图表设置")
        toolbar_layout = QHBoxLayout(toolbar_group)
        toolbar_layout.setSpacing(15)
        
        # 统计类型
        toolbar_layout.addWidget(QLabel("数据类型:"))
        self.chart_type = QComboBox()
        self.chart_type.addItems(["支出", "收入"])
        self.chart_type.setCurrentIndex(0)
        self.chart_type.currentIndexChanged.connect(self.refresh_data)
        toolbar_layout.addWidget(self.chart_type)
        
        # 时间范围
        toolbar_layout.addWidget(QLabel("时间范围:"))
        self.time_preset = QComboBox()
        self.time_preset.addItems([
            "本周", "本月", "上月", "近3个月", "近6个月", "本年", "自定义"
        ])
        self.time_preset.setCurrentIndex(1)  # 默认本月
        self.time_preset.currentIndexChanged.connect(self.on_time_preset_changed)
        toolbar_layout.addWidget(self.time_preset)
        
        # 开始日期
        toolbar_layout.addWidget(QLabel("开始:"))
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate().addMonths(-1))
        toolbar_layout.addWidget(self.start_date)
        
        # 结束日期
        toolbar_layout.addWidget(QLabel("结束:"))
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate())
        toolbar_layout.addWidget(self.end_date)
        
        # 刷新按钮
        refresh_btn = QPushButton("🔄 刷新图表")
        refresh_btn.setMinimumHeight(35)
        refresh_btn.clicked.connect(self.refresh_data)
        toolbar_layout.addWidget(refresh_btn)
        
        toolbar_layout.addStretch()
        main_layout.addWidget(toolbar_group)
        
        # 标签页
        self.tab_widget = QTabWidget()
        
        # 饼图标签页
        pie_tab = QWidget()
        pie_layout = QVBoxLayout(pie_tab)
        
        # 饼图说明
        pie_info = QLabel("饼图显示各类别支出/收入的占比情况")
        pie_info.setFont(QFont("Microsoft YaHei", 10))
        pie_info.setStyleSheet("color: #666; padding: 5px;")
        pie_layout.addWidget(pie_info)
        
        # 饼图画布
        self.pie_canvas = ChartsCanvas(self, width=8, height=6)
        pie_layout.addWidget(self.pie_canvas)
        
        # 饼图工具栏
        self.pie_toolbar = NavigationToolbar(self.pie_canvas, self)
        pie_layout.addWidget(self.pie_toolbar)
        
        self.tab_widget.addTab(pie_tab, "📊 分类占比饼图")
        
        # 折线图标签页
        line_tab = QWidget()
        line_layout = QVBoxLayout(line_tab)
        
        # 折线图说明
        line_info = QLabel("折线图显示每日支出/收入的趋势变化")
        line_info.setFont(QFont("Microsoft YaHei", 10))
        line_info.setStyleSheet("color: #666; padding: 5px;")
        line_layout.addWidget(line_info)
        
        # 折线图画布
        self.line_canvas = ChartsCanvas(self, width=8, height=6)
        line_layout.addWidget(self.line_canvas)
        
        # 折线图工具栏
        self.line_toolbar = NavigationToolbar(self.line_canvas, self)
        line_layout.addWidget(self.line_toolbar)
        
        self.tab_widget.addTab(line_tab, "📈 收支趋势折线图")
        
        main_layout.addWidget(self.tab_widget)
    
    def on_time_preset_changed(self, index):
        today = QDate.currentDate()
        
        if index == 0:  # 本周
            weekday = today.dayOfWeek()
            if weekday == 7:  # 周日
                monday = today.addDays(-6)
            else:
                monday = today.addDays(-(weekday - 1))
            self.start_date.setDate(monday)
            self.end_date.setDate(today)
        elif index == 1:  # 本月
            first_day = QDate(today.year(), today.month(), 1)
            self.start_date.setDate(first_day)
            self.end_date.setDate(today)
        elif index == 2:  # 上月
            if today.month() == 1:
                last_month = 12
                last_year = today.year() - 1
            else:
                last_month = today.month() - 1
                last_year = today.year()
            
            first_day = QDate(last_year, last_month, 1)
            last_day = first_day.addMonths(1).addDays(-1)
            self.start_date.setDate(first_day)
            self.end_date.setDate(last_day)
        elif index == 3:  # 近3个月
            self.start_date.setDate(today.addMonths(-3))
            self.end_date.setDate(today)
        elif index == 4:  # 近6个月
            self.start_date.setDate(today.addMonths(-6))
            self.end_date.setDate(today)
        elif index == 5:  # 本年
            first_day = QDate(today.year(), 1, 1)
            self.start_date.setDate(first_day)
            self.end_date.setDate(today)
        
        self.refresh_data()
    
    def refresh_data(self):
        # 获取统计类型
        chart_type_text = self.chart_type.currentText()
        trans_type = "expense" if chart_type_text == "支出" else "income"
        
        # 获取日期范围
        start_date = self.start_date.date().toString("yyyy-MM-dd")
        end_date = self.end_date.date().toString("yyyy-MM-dd")
        
        # 获取交易数据
        transactions = db_manager.get_transactions(start_date, end_date, trans_type)
        
        # 绘制饼图
        self.draw_pie_chart(transactions, chart_type_text, start_date, end_date)
        
        # 绘制折线图
        self.draw_line_chart(transactions, chart_type_text, start_date, end_date)
    
    def draw_pie_chart(self, transactions, chart_type, start_date, end_date):
        # 清除旧图表
        self.pie_canvas.fig.clear()
        
        # 计算标签统计
        tag_stats = {}
        total_amount = 0.0
        
        for trans in transactions:
            amount = trans['amount']
            total_amount += amount
            for tag in trans['tags']:
                if tag not in tag_stats:
                    tag_stats[tag] = 0.0
                tag_stats[tag] += amount
        
        # 创建子图
        ax = self.pie_canvas.fig.add_subplot(111)
        
        if not tag_stats:
            # 没有数据
            ax.text(0.5, 0.5, "暂无数据", fontsize=16, ha='center', va='center', fontfamily=CHINESE_FONT)
            ax.set_title(f"{chart_type}分类占比 ({start_date} 至 {end_date})", fontsize=14, pad=20, fontfamily=CHINESE_FONT)
            ax.axis('off')
        else:
            # 按金额排序
            sorted_tags = sorted(tag_stats.items(), key=lambda x: x[1], reverse=True)
            
            # 准备数据
            labels = []
            sizes = []
            colors = [
                '#0078d4', '#00b894', '#fdcb6e', '#e17055', '#d63031',
                '#6c5ce7', '#00cec9', '#fd79a8', '#e84393', '#a29bfe'
            ]
            
            # 只显示前10个标签，其他合并为"其他"
            other_amount = 0.0
            for i, (tag, amount) in enumerate(sorted_tags):
                if i < 10:
                    labels.append(f"{tag}\n¥{amount:.2f}")
                    sizes.append(amount)
                else:
                    other_amount += amount
            
            if other_amount > 0:
                labels.append(f"其他\n¥{other_amount:.2f}")
                sizes.append(other_amount)
            
            # 绘制饼图
            wedges, texts, autotexts = ax.pie(
                sizes,
                labels=labels,
                autopct='%1.1f%%',
                startangle=90,
                colors=colors[:len(labels)],
                wedgeprops=dict(width=0.3, edgecolor='w'),
                textprops=dict(fontsize=10, fontfamily=CHINESE_FONT)
            )
            
            # 设置百分比文本样式 - 显式设置字体
            for autotext in autotexts:
                autotext.set_fontsize(10)
                autotext.set_fontweight('bold')
                autotext.set_fontfamily(CHINESE_FONT)
                autotext.set_color('white')
            
            # 设置标签文本样式
            for text in texts:
                text.set_fontfamily(CHINESE_FONT)
                text.set_fontsize(10)
            
            # 设置标题 - 显式设置字体
            ax.set_title(
                f"{chart_type}分类占比 ({start_date} 至 {end_date})\n总{chart_type}金额: ¥{total_amount:.2f}",
                fontsize=14,
                pad=20,
                fontfamily=CHINESE_FONT
            )
            
            # 确保饼图是圆形
            ax.axis('equal')
            
            # 添加图例
            legend = ax.legend(
                wedges,
                [label.split('\n')[0] for label in labels],
                loc="best",
                bbox_to_anchor=(1, 0, 0.5, 1),
                prop={'family': CHINESE_FONT, 'size': 10}
            )
        
        # 调整布局
        self.pie_canvas.fig.tight_layout()
        self.pie_canvas.draw()
    
    def draw_line_chart(self, transactions, chart_type, start_date, end_date):
        # 清除旧图表
        self.line_canvas.fig.clear()
        
        # 转换日期范围
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # 计算天数差
        days_diff = (end - start).days + 1
        
        # 根据时间范围决定聚合粒度
        if days_diff <= 31:
            # 一个月内，按天显示
            aggregate_type = "day"
        elif days_diff <= 90:
            # 3个月内，按天显示但可能需要简化
            aggregate_type = "day"
        else:
            # 超过3个月，按月显示
            aggregate_type = "month"
        
        # 统计数据
        date_stats = {}
        
        if aggregate_type == "day":
            # 按天统计
            for trans in transactions:
                date_str = trans['date']
                if date_str not in date_stats:
                    date_stats[date_str] = 0.0
                date_stats[date_str] += trans['amount']
            
            # 生成完整日期序列
            all_dates = []
            current = start
            while current <= end:
                date_str = current.strftime("%Y-%m-%d")
                all_dates.append(date_str)
                current += timedelta(days=1)
            
            # 准备绘图数据
            dates = all_dates
            amounts = [date_stats.get(d, 0.0) for d in all_dates]
            
            # 简化日期显示
            if len(dates) > 30:
                # 超过30天，只显示每周的日期
                display_dates = []
                display_amounts = []
                for i, (d, a) in enumerate(zip(dates, amounts)):
                    if i % 7 == 0 or i == len(dates) - 1:
                        display_dates.append(d[5:])  # 只显示月-日
                        display_amounts.append(a)
                dates_for_plot = display_dates
                amounts_for_plot = display_amounts
            else:
                dates_for_plot = [d[5:] for d in dates]  # 只显示月-日
                amounts_for_plot = amounts
            
        else:
            # 按月统计
            for trans in transactions:
                date_str = trans['date']
                month_str = date_str[:7]  # 只取年-月
                if month_str not in date_stats:
                    date_stats[month_str] = 0.0
                date_stats[month_str] += trans['amount']
            
            # 生成完整月份序列
            all_months = []
            current_year = start.year
            current_month = start.month
            end_year = end.year
            end_month = end.month
            
            while (current_year < end_year) or (current_year == end_year and current_month <= end_month):
                month_str = f"{current_year}-{current_month:02d}"
                all_months.append(month_str)
                
                if current_month == 12:
                    current_month = 1
                    current_year += 1
                else:
                    current_month += 1
            
            # 准备绘图数据
            dates_for_plot = all_months
            amounts_for_plot = [date_stats.get(m, 0.0) for m in all_months]
        
        # 创建子图
        ax = self.line_canvas.fig.add_subplot(111)
        
        if not amounts_for_plot or all(a == 0 for a in amounts_for_plot):
            # 没有数据
            ax.text(0.5, 0.5, "暂无数据", fontsize=16, ha='center', va='center', fontfamily=CHINESE_FONT)
            ax.set_title(f"{chart_type}趋势 ({start_date} 至 {end_date})", fontsize=14, pad=20, fontfamily=CHINESE_FONT)
            ax.axis('off')
        else:
            # 绘制折线图
            line_color = '#0078d4' if chart_type == "支出" else '#00b894'
            
            ax.plot(
                dates_for_plot,
                amounts_for_plot,
                marker='o',
                linestyle='-',
                color=line_color,
                linewidth=2,
                markersize=6,
                markerfacecolor=line_color
            )
            
            # 填充面积
            ax.fill_between(
                dates_for_plot,
                amounts_for_plot,
                alpha=0.3,
                color=line_color
            )
            
            # 在数据点上显示数值
            for i, (date, amount) in enumerate(zip(dates_for_plot, amounts_for_plot)):
                if amount > 0:
                    ax.annotate(
                        f"¥{amount:.0f}",
                        (date, amount),
                        textcoords="offset points",
                        xytext=(0, 10),
                        ha='center',
                        fontsize=9,
                        fontweight='bold',
                        fontfamily=CHINESE_FONT
                    )
            
            # 设置标题 - 显式设置字体
            ax.set_title(
                f"{chart_type}趋势 ({start_date} 至 {end_date})",
                fontsize=14,
                pad=20,
                fontfamily=CHINESE_FONT
            )
            
            # 设置Y轴标签 - 显式设置字体
            ax.set_ylabel(
                f"{chart_type}金额 (¥)", 
                fontsize=12,
                fontfamily=CHINESE_FONT
            )
            
            # 设置网格
            ax.grid(True, linestyle='--', alpha=0.7)
            
            # 设置X轴标签旋转和字体
            plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
            for label in ax.get_xticklabels():
                label.set_fontfamily(CHINESE_FONT)
            
            # 设置Y轴标签字体
            for label in ax.get_yticklabels():
                label.set_fontfamily(CHINESE_FONT)
            
            # 设置Y轴从0开始
            ax.set_ylim(bottom=0)
            
            # 添加均值线
            avg_amount = sum(amounts_for_plot) / len(amounts_for_plot)
            ax.axhline(
                y=avg_amount,
                color='#d63031',
                linestyle='--',
                linewidth=1.5,
                label=f'平均值: ¥{avg_amount:.2f}'
            )
            
            # 设置图例字体
            ax.legend(prop={'family': CHINESE_FONT, 'size': 10})
        
        # 调整布局
        self.line_canvas.fig.tight_layout()
        self.line_canvas.draw()
