import sys
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QSpinBox, QDoubleSpinBox, QGroupBox, QMessageBox,
    QProgressBar, QScrollArea, QGridLayout, QFrame
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont, QColor, QBrush
from core.database import db_manager

class BudgetWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.refresh_data()
    
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # 顶部工具栏
        toolbar_group = QGroupBox("预算设置")
        toolbar_layout = QHBoxLayout(toolbar_group)
        toolbar_layout.setSpacing(15)
        
        # 月份选择
        toolbar_layout.addWidget(QLabel("选择月份:"))
        self.month_combo = QComboBox()
        self.month_combo.setMinimumWidth(150)
        self.populate_month_combo()
        self.month_combo.currentIndexChanged.connect(self.on_month_changed)
        toolbar_layout.addWidget(self.month_combo)
        
        # 总预算
        toolbar_layout.addWidget(QLabel("月度总预算:"))
        self.total_budget_spin = QDoubleSpinBox()
        self.total_budget_spin.setRange(0.0, 9999999.99)
        self.total_budget_spin.setDecimals(2)
        self.total_budget_spin.setMinimumHeight(35)
        self.total_budget_spin.setPrefix("¥ ")
        toolbar_layout.addWidget(self.total_budget_spin)
        
        # 保存按钮
        save_budget_btn = QPushButton("💾 保存预算")
        save_budget_btn.setMinimumHeight(35)
        save_budget_btn.setStyleSheet("background-color: #0078d4; color: white;")
        save_budget_btn.clicked.connect(self.on_save_budget)
        toolbar_layout.addWidget(save_budget_btn)
        
        toolbar_layout.addStretch()
        main_layout.addWidget(toolbar_group)
        
        # 预算概览
        overview_group = QGroupBox("预算概览")
        overview_layout = QGridLayout(overview_group)
        
        # 总预算
        self.total_budget_label = QLabel("总预算: ¥0.00")
        self.total_budget_label.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        overview_layout.addWidget(self.total_budget_label, 0, 0)
        
        # 已支出
        self.spent_label = QLabel("已支出: ¥0.00")
        self.spent_label.setFont(QFont("Microsoft YaHei", 12))
        overview_layout.addWidget(self.spent_label, 0, 1)
        
        # 剩余预算
        self.remaining_label = QLabel("剩余预算: ¥0.00")
        self.remaining_label.setFont(QFont("Microsoft YaHei", 12))
        overview_layout.addWidget(self.remaining_label, 0, 2)
        
        # 使用比例
        self.usage_progress = QProgressBar()
        self.usage_progress.setMinimumHeight(30)
        self.usage_progress.setRange(0, 100)
        overview_layout.addWidget(self.usage_progress, 1, 0, 1, 3)
        
        main_layout.addWidget(overview_group)
        
        # 标签预算设置
        tags_group = QGroupBox("标签预算设置")
        tags_layout = QVBoxLayout(tags_group)
        
        # 标签预算表格
        self.tags_budget_table = QTableWidget()
        self.tags_budget_table.setColumnCount(5)
        self.tags_budget_table.setHorizontalHeaderLabels([
            "标签名称", "预算金额", "已支出", "剩余金额", "使用比例"
        ])
        
        # 设置表格样式
        header = self.tags_budget_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        
        self.tags_budget_table.setColumnWidth(1, 120)
        self.tags_budget_table.setColumnWidth(2, 120)
        self.tags_budget_table.setColumnWidth(3, 120)
        
        self.tags_budget_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tags_budget_table.setEditTriggers(QTableWidget.EditTrigger.DoubleClicked)
        
        # 允许编辑预算金额列
        self.tags_budget_table.itemChanged.connect(self.on_tag_budget_changed)
        
        tags_layout.addWidget(self.tags_budget_table)
        
        # 保存标签预算按钮
        save_tags_btn = QPushButton("💾 保存标签预算")
        save_tags_btn.setMinimumHeight(35)
        save_tags_btn.setStyleSheet("background-color: #0078d4; color: white;")
        save_tags_btn.clicked.connect(self.on_save_tag_budgets)
        tags_layout.addWidget(save_tags_btn)
        
        main_layout.addWidget(tags_group)
        
        # 超支预警标签
        self.warning_label = QLabel("")
        self.warning_label.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self.warning_label.setStyleSheet("color: #d63031; padding: 10px; background-color: #ffebee; border-radius: 5px;")
        self.warning_label.hide()
        main_layout.addWidget(self.warning_label)
    
    def populate_month_combo(self):
        self.month_combo.blockSignals(True)
        self.month_combo.clear()
        
        # 添加最近12个月
        today = QDate.currentDate()
        for i in range(-6, 6):
            month_date = today.addMonths(i)
            month_str = month_date.toString("yyyy-MM")
            self.month_combo.addItem(month_str, month_str)
        
        # 设置当前月份
        current_index = self.month_combo.findData(today.toString("yyyy-MM"))
        if current_index >= 0:
            self.month_combo.setCurrentIndex(current_index)
        
        self.month_combo.blockSignals(False)
    
    def on_month_changed(self, index):
        self.refresh_data()
    
    def on_tag_budget_changed(self, item):
        # 只有预算金额列可以编辑
        if item.column() != 1:
            return
        
        # 尝试转换为数字
        try:
            value = float(item.text().replace("¥", "").strip())
            if value < 0:
                raise ValueError
        except:
            # 如果输入无效，恢复原值
            row = item.row()
            original_value = self.tags_budget_table.item(row, 1).data(Qt.ItemDataRole.UserRole)
            if original_value is not None:
                item.setText(f"¥{original_value:.2f}")
            else:
                item.setText("¥0.00")
    
    def get_current_month(self):
        return self.month_combo.currentData()
    
    def refresh_data(self):
        month = self.get_current_month()
        
        # 获取预算设置
        budget = db_manager.get_budget(month)
        total_budget = budget['total_budget'] if budget else 0.0
        tag_budgets = budget['tag_budgets'] if budget and budget['tag_budgets'] else {}
        
        # 获取本月支出数据
        year, month_num = map(int, month.split('-'))
        start_date = f"{year}-{month_num:02d}-01"
        if month_num == 12:
            end_date = f"{year+1}-01-01"
        else:
            end_date = f"{year}-{month_num+1:02d}-01"
        
        # 获取支出交易
        transactions = db_manager.get_transactions(start_date, end_date, "expense")
        
        # 计算总支出
        total_spent = 0.0
        tag_spent = {}
        
        for trans in transactions:
            amount = trans['amount']
            total_spent += amount
            
            for tag in trans['tags']:
                if tag not in tag_spent:
                    tag_spent[tag] = 0.0
                tag_spent[tag] += amount
        
        # 更新总预算显示
        self.total_budget_spin.blockSignals(True)
        self.total_budget_spin.setValue(total_budget)
        self.total_budget_spin.blockSignals(False)
        
        # 更新概览
        self.total_budget_label.setText(f"总预算: ¥{total_budget:.2f}")
        self.spent_label.setText(f"已支出: ¥{total_spent:.2f}")
        
        if total_budget > 0:
            remaining = total_budget - total_spent
            self.remaining_label.setText(f"剩余预算: ¥{remaining:.2f}")
            
            # 设置剩余预算颜色
            if remaining < 0:
                self.remaining_label.setStyleSheet("color: #d63031;")
            elif remaining < total_budget * 0.2:
                self.remaining_label.setStyleSheet("color: #fdcb6e;")
            else:
                self.remaining_label.setStyleSheet("color: #00b894;")
            
            # 更新进度条
            usage_percentage = min(int((total_spent / total_budget) * 100), 100)
            self.usage_progress.setValue(usage_percentage)
            
            # 设置进度条颜色
            if usage_percentage >= 100:
                self.usage_progress.setStyleSheet("""
                    QProgressBar {
                        border: 1px solid #ccc;
                        border-radius: 5px;
                        text-align: center;
                    }
                    QProgressBar::chunk {
                        background-color: #d63031;
                        border-radius: 4px;
                    }
                """)
            elif usage_percentage >= 80:
                self.usage_progress.setStyleSheet("""
                    QProgressBar {
                        border: 1px solid #ccc;
                        border-radius: 5px;
                        text-align: center;
                    }
                    QProgressBar::chunk {
                        background-color: #fdcb6e;
                        border-radius: 4px;
                    }
                """)
            else:
                self.usage_progress.setStyleSheet("""
                    QProgressBar {
                        border: 1px solid #ccc;
                        border-radius: 5px;
                        text-align: center;
                    }
                    QProgressBar::chunk {
                        background-color: #00b894;
                        border-radius: 4px;
                    }
                """)
        else:
            self.remaining_label.setText("剩余预算: 未设置")
            self.remaining_label.setStyleSheet("color: #888;")
            self.usage_progress.setValue(0)
        
        # 检查超支
        over_budget_tags = []
        if total_budget > 0 and total_spent > total_budget:
            over_budget_tags.append(f"总预算超支 ¥{total_spent - total_budget:.2f}")
        
        # 获取所有支出标签
        all_tags = db_manager.get_all_tags("expense")
        
        # 更新标签预算表格
        self.tags_budget_table.blockSignals(True)
        self.tags_budget_table.setRowCount(len(all_tags))
        
        for row, tag in enumerate(all_tags):
            tag_name = tag['name']
            
            # 标签名称
            name_item = QTableWidgetItem(tag_name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tags_budget_table.setItem(row, 0, name_item)
            
            # 预算金额
            budget_amount = tag_budgets.get(tag_name, 0.0)
            budget_item = QTableWidgetItem(f"¥{budget_amount:.2f}")
            budget_item.setData(Qt.ItemDataRole.UserRole, budget_amount)
            self.tags_budget_table.setItem(row, 1, budget_item)
            
            # 已支出
            spent = tag_spent.get(tag_name, 0.0)
            spent_item = QTableWidgetItem(f"¥{spent:.2f}")
            spent_item.setFlags(spent_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            spent_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.tags_budget_table.setItem(row, 2, spent_item)
            
            # 剩余金额
            if budget_amount > 0:
                remaining = budget_amount - spent
                remaining_item = QTableWidgetItem(f"¥{remaining:.2f}")
                remaining_item.setFlags(remaining_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                remaining_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                
                if remaining < 0:
                    remaining_item.setForeground(QBrush(QColor("#d63031")))
                    over_budget_tags.append(f"标签 '{tag_name}' 超支 ¥{abs(remaining):.2f}")
                elif remaining < budget_amount * 0.2:
                    remaining_item.setForeground(QBrush(QColor("#fdcb6e")))
                else:
                    remaining_item.setForeground(QBrush(QColor("#00b894")))
                
                self.tags_budget_table.setItem(row, 3, remaining_item)
                
                # 使用比例
                usage_percentage = min(int((spent / budget_amount) * 100), 100)
                usage_item = QTableWidgetItem(f"{usage_percentage}%")
                usage_item.setFlags(usage_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                usage_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                
                # 创建进度条
                progress = QProgressBar()
                progress.setRange(0, 100)
                progress.setValue(usage_percentage)
                progress.setFormat(f"{usage_percentage}%")
                
                if usage_percentage >= 100:
                    progress.setStyleSheet("""
                        QProgressBar {
                            border: 1px solid #ccc;
                            border-radius: 3px;
                            text-align: center;
                        }
                        QProgressBar::chunk {
                            background-color: #d63031;
                            border-radius: 2px;
                        }
                    """)
                elif usage_percentage >= 80:
                    progress.setStyleSheet("""
                        QProgressBar {
                            border: 1px solid #ccc;
                            border-radius: 3px;
                            text-align: center;
                        }
                        QProgressBar::chunk {
                            background-color: #fdcb6e;
                            border-radius: 2px;
                        }
                    """)
                else:
                    progress.setStyleSheet("""
                        QProgressBar {
                            border: 1px solid #ccc;
                            border-radius: 3px;
                            text-align: center;
                        }
                        QProgressBar::chunk {
                            background-color: #00b894;
                            border-radius: 2px;
                        }
                    """)
                
                self.tags_budget_table.setCellWidget(row, 4, progress)
            else:
                # 没有设置预算
                remaining_item = QTableWidgetItem("未设置")
                remaining_item.setFlags(remaining_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                remaining_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.tags_budget_table.setItem(row, 3, remaining_item)
                
                usage_item = QTableWidgetItem("-")
                usage_item.setFlags(usage_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                usage_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tags_budget_table.setItem(row, 4, usage_item)
        
        self.tags_budget_table.blockSignals(False)
        
        # 显示超支预警
        if over_budget_tags:
            warning_text = "⚠️ 超支预警: " + "; ".join(over_budget_tags)
            self.warning_label.setText(warning_text)
            self.warning_label.show()
            
            # 弹出对话框警告
            QMessageBox.warning(
                self,
                "超支预警",
                warning_text
            )
        else:
            self.warning_label.hide()
    
    def on_save_budget(self):
        month = self.get_current_month()
        total_budget = self.total_budget_spin.value()
        
        # 获取当前标签预算
        tag_budgets = {}
        for row in range(self.tags_budget_table.rowCount()):
            name_item = self.tags_budget_table.item(row, 0)
            budget_item = self.tags_budget_table.item(row, 1)
            
            if name_item and budget_item:
                tag_name = name_item.text()
                try:
                    budget_amount = float(budget_item.text().replace("¥", "").strip())
                    tag_budgets[tag_name] = budget_amount
                except:
                    pass
        
        try:
            db_manager.set_budget(month, total_budget, tag_budgets)
            QMessageBox.information(self, "成功", "预算保存成功！")
            self.refresh_data()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存预算失败：{str(e)}")
    
    def on_save_tag_budgets(self):
        self.on_save_budget()
