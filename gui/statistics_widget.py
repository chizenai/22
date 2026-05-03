import sys
from datetime import datetime, date, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QDateEdit, QGroupBox, QSplitter, QFrame, QScrollArea,
    QTabWidget, QGridLayout
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont, QColor, QBrush
from core.database import db_manager

class StatisticsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.refresh_data()
    
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # 顶部工具栏
        toolbar_group = QGroupBox("统计设置")
        toolbar_layout = QHBoxLayout(toolbar_group)
        toolbar_layout.setSpacing(15)
        
        # 统计类型
        toolbar_layout.addWidget(QLabel("统计类型:"))
        self.stat_type = QComboBox()
        self.stat_type.addItems(["支出统计", "收入统计"])
        self.stat_type.currentIndexChanged.connect(self.on_stat_type_changed)
        toolbar_layout.addWidget(self.stat_type)
        
        # 时间范围预设
        toolbar_layout.addWidget(QLabel("时间范围:"))
        self.time_preset = QComboBox()
        self.time_preset.addItems([
            "今日", "本周", "本月", "上月", "本年", "自定义"
        ])
        self.time_preset.setCurrentIndex(2)  # 默认本月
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
        refresh_btn = QPushButton("🔄 刷新统计")
        refresh_btn.setMinimumHeight(35)
        refresh_btn.clicked.connect(self.refresh_data)
        toolbar_layout.addWidget(refresh_btn)
        
        toolbar_layout.addStretch()
        main_layout.addWidget(toolbar_group)
        
        # 汇总信息
        summary_group = QGroupBox("数据汇总")
        summary_layout = QGridLayout(summary_group)
        
        # 总金额
        self.total_amount_label = QLabel("总金额: ¥0.00")
        self.total_amount_label.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        self.total_amount_label.setStyleSheet("color: #0078d4;")
        summary_layout.addWidget(self.total_amount_label, 0, 0)
        
        # 交易笔数
        self.transaction_count_label = QLabel("交易笔数: 0")
        self.transaction_count_label.setFont(QFont("Microsoft YaHei", 12))
        summary_layout.addWidget(self.transaction_count_label, 0, 1)
        
        # 日均金额
        self.daily_avg_label = QLabel("日均金额: ¥0.00")
        self.daily_avg_label.setFont(QFont("Microsoft YaHei", 12))
        summary_layout.addWidget(self.daily_avg_label, 0, 2)
        
        # 最大单笔
        self.max_transaction_label = QLabel("最大单笔: ¥0.00")
        self.max_transaction_label.setFont(QFont("Microsoft YaHei", 12))
        summary_layout.addWidget(self.max_transaction_label, 1, 0)
        
        # 最小单笔
        self.min_transaction_label = QLabel("最小单笔: ¥0.00")
        self.min_transaction_label.setFont(QFont("Microsoft YaHei", 12))
        summary_layout.addWidget(self.min_transaction_label, 1, 1)
        
        # 平均单笔
        self.avg_transaction_label = QLabel("平均单笔: ¥0.00")
        self.avg_transaction_label.setFont(QFont("Microsoft YaHei", 12))
        summary_layout.addWidget(self.avg_transaction_label, 1, 2)
        
        main_layout.addWidget(summary_group)
        
        # 标签统计表格
        tags_group = QGroupBox("按标签统计")
        tags_layout = QVBoxLayout(tags_group)
        
        self.tags_table = QTableWidget()
        self.tags_table.setColumnCount(4)
        self.tags_table.setHorizontalHeaderLabels([
            "标签名称", "金额", "占比", "交易笔数"
        ])
        
        # 设置表格样式
        header = self.tags_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        
        self.tags_table.setColumnWidth(1, 150)
        self.tags_table.setColumnWidth(2, 100)
        self.tags_table.setColumnWidth(3, 100)
        
        self.tags_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tags_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        tags_layout.addWidget(self.tags_table)
        main_layout.addWidget(tags_group)
        
        # 按日期统计
        daily_group = QGroupBox("按日期统计")
        daily_layout = QVBoxLayout(daily_group)
        
        self.daily_table = QTableWidget()
        self.daily_table.setColumnCount(4)
        self.daily_table.setHorizontalHeaderLabels([
            "日期", "金额", "交易笔数", "累计金额"
        ])
        
        # 设置表格样式
        header = self.daily_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        
        self.daily_table.setColumnWidth(0, 120)
        self.daily_table.setColumnWidth(1, 150)
        self.daily_table.setColumnWidth(2, 100)
        
        self.daily_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.daily_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        daily_layout.addWidget(self.daily_table)
        main_layout.addWidget(daily_group)
    
    def on_stat_type_changed(self, index):
        self.refresh_data()
    
    def on_time_preset_changed(self, index):
        today = QDate.currentDate()
        
        if index == 0:  # 今日
            self.start_date.setDate(today)
            self.end_date.setDate(today)
        elif index == 1:  # 本周
            # 获取本周第一天（周一）
            weekday = today.dayOfWeek()
            if weekday == 7:  # 周日
                monday = today.addDays(-6)
            else:
                monday = today.addDays(-(weekday - 1))
            self.start_date.setDate(monday)
            self.end_date.setDate(today)
        elif index == 2:  # 本月
            first_day = QDate(today.year(), today.month(), 1)
            self.start_date.setDate(first_day)
            self.end_date.setDate(today)
        elif index == 3:  # 上月
            # 上个月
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
        elif index == 4:  # 本年
            first_day = QDate(today.year(), 1, 1)
            self.start_date.setDate(first_day)
            self.end_date.setDate(today)
        
        self.refresh_data()
    
    def refresh_data(self):
        # 获取统计类型
        stat_type_text = self.stat_type.currentText()
        trans_type = "expense" if stat_type_text == "支出统计" else "income"
        
        # 获取日期范围
        start_date = self.start_date.date().toString("yyyy-MM-dd")
        end_date = self.end_date.date().toString("yyyy-MM-dd")
        
        # 获取交易数据
        transactions = db_manager.get_transactions(start_date, end_date, trans_type)
        
        # 计算汇总信息
        total_amount = 0.0
        transaction_count = len(transactions)
        max_amount = 0.0
        min_amount = float('inf')
        
        # 按日期统计
        daily_stats = {}
        # 按标签统计
        tag_stats = {}
        tag_transaction_counts = {}
        
        for trans in transactions:
            amount = trans['amount']
            total_amount += amount
            
            if amount > max_amount:
                max_amount = amount
            if amount < min_amount:
                min_amount = amount
            
            # 按日期统计
            date_str = trans['date']
            if date_str not in daily_stats:
                daily_stats[date_str] = {
                    'amount': 0.0,
                    'count': 0
                }
            daily_stats[date_str]['amount'] += amount
            daily_stats[date_str]['count'] += 1
            
            # 按标签统计
            for tag in trans['tags']:
                if tag not in tag_stats:
                    tag_stats[tag] = 0.0
                    tag_transaction_counts[tag] = 0
                tag_stats[tag] += amount
                tag_transaction_counts[tag] += 1
        
        # 更新汇总信息
        if transaction_count > 0:
            # 计算日期差
            start = self.start_date.date()
            end = self.end_date.date()
            days = start.daysTo(end) + 1
            
            self.total_amount_label.setText(f"总金额: ¥{total_amount:.2f}")
            self.transaction_count_label.setText(f"交易笔数: {transaction_count}")
            self.daily_avg_label.setText(f"日均金额: ¥{total_amount/days:.2f}")
            self.max_transaction_label.setText(f"最大单笔: ¥{max_amount:.2f}")
            self.min_transaction_label.setText(f"最小单笔: ¥{min_amount:.2f}")
            self.avg_transaction_label.setText(f"平均单笔: ¥{total_amount/transaction_count:.2f}")
        else:
            self.total_amount_label.setText("总金额: ¥0.00")
            self.transaction_count_label.setText("交易笔数: 0")
            self.daily_avg_label.setText("日均金额: ¥0.00")
            self.max_transaction_label.setText("最大单笔: ¥0.00")
            self.min_transaction_label.setText("最小单笔: ¥0.00")
            self.avg_transaction_label.setText("平均单笔: ¥0.00")
        
        # 更新标签统计表格
        self.tags_table.setRowCount(len(tag_stats))
        
        # 按金额排序
        sorted_tags = sorted(tag_stats.items(), key=lambda x: x[1], reverse=True)
        
        for row, (tag, amount) in enumerate(sorted_tags):
            # 标签名称
            tag_item = QTableWidgetItem(tag)
            self.tags_table.setItem(row, 0, tag_item)
            
            # 金额
            amount_item = QTableWidgetItem(f"¥{amount:.2f}")
            amount_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.tags_table.setItem(row, 1, amount_item)
            
            # 占比
            if total_amount > 0:
                percentage = (amount / total_amount) * 100
                percentage_item = QTableWidgetItem(f"{percentage:.1f}%")
            else:
                percentage_item = QTableWidgetItem("0.0%")
            percentage_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tags_table.setItem(row, 2, percentage_item)
            
            # 交易笔数
            count_item = QTableWidgetItem(str(tag_transaction_counts[tag]))
            count_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tags_table.setItem(row, 3, count_item)
        
        # 更新按日期统计表格
        sorted_dates = sorted(daily_stats.items(), key=lambda x: x[0], reverse=True)
        
        self.daily_table.setRowCount(len(sorted_dates))
        
        cumulative_amount = 0.0
        for row, (date_str, data) in enumerate(sorted_dates):
            # 日期
            date_item = QTableWidgetItem(date_str)
            date_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.daily_table.setItem(row, 0, date_item)
            
            # 金额
            amount = data['amount']
            cumulative_amount += amount
            amount_item = QTableWidgetItem(f"¥{amount:.2f}")
            amount_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.daily_table.setItem(row, 1, amount_item)
            
            # 交易笔数
            count_item = QTableWidgetItem(str(data['count']))
            count_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.daily_table.setItem(row, 2, count_item)
            
            # 累计金额
            cumulative_item = QTableWidgetItem(f"¥{cumulative_amount:.2f}")
            cumulative_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.daily_table.setItem(row, 3, cumulative_item)
