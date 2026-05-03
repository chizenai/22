import sys
from datetime import datetime, date
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit,
    QDialog, QMessageBox, QGroupBox, QCheckBox, QListWidget,
    QListWidgetItem, QSplitter, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont, QColor, QBrush
from core.database import db_manager

class TransactionsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_transaction_id = None
        self.init_ui()
        self.refresh_data()
    
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # 顶部工具栏
        toolbar_layout = QHBoxLayout()
        
        # 筛选区域
        filter_group = QGroupBox("筛选条件")
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.setSpacing(10)
        
        # 类型筛选
        filter_layout.addWidget(QLabel("类型:"))
        self.type_filter = QComboBox()
        self.type_filter.addItems(["全部", "收入", "支出"])
        self.type_filter.currentIndexChanged.connect(self.refresh_data)
        filter_layout.addWidget(self.type_filter)
        
        # 日期范围
        filter_layout.addWidget(QLabel("开始日期:"))
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate().addMonths(-1))
        self.start_date.dateChanged.connect(self.refresh_data)
        filter_layout.addWidget(self.start_date)
        
        filter_layout.addWidget(QLabel("结束日期:"))
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate())
        self.end_date.dateChanged.connect(self.refresh_data)
        filter_layout.addWidget(self.end_date)
        
        # 刷新按钮
        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self.refresh_data)
        filter_layout.addWidget(refresh_btn)
        
        filter_layout.addStretch()
        toolbar_layout.addWidget(filter_group)
        
        main_layout.addLayout(toolbar_layout)
        
        # 表格和表单分割
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧表格
        table_group = QGroupBox("收支记录列表")
        table_layout = QVBoxLayout(table_group)
        
        # 表格
        self.transaction_table = QTableWidget()
        self.transaction_table.setColumnCount(7)
        self.transaction_table.setHorizontalHeaderLabels([
            "ID", "日期", "类型", "金额", "标签", "备注", "操作"
        ])
        
        # 设置表格样式
        header = self.transaction_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        
        self.transaction_table.setColumnWidth(0, 50)
        self.transaction_table.setColumnWidth(1, 100)
        self.transaction_table.setColumnWidth(2, 70)
        self.transaction_table.setColumnWidth(3, 100)
        self.transaction_table.setColumnWidth(6, 100)
        
        self.transaction_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.transaction_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.transaction_table.itemClicked.connect(self.on_table_item_clicked)
        
        table_layout.addWidget(self.transaction_table)
        
        # 底部统计
        stats_layout = QHBoxLayout()
        self.stats_label = QLabel("")
        self.stats_label.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        stats_layout.addWidget(self.stats_label)
        stats_layout.addStretch()
        table_layout.addLayout(stats_layout)
        
        splitter.addWidget(table_group)
        
        # 右侧表单
        form_group = QGroupBox("添加/编辑记录")
        form_layout = QVBoxLayout(form_group)
        form_layout.setSpacing(10)
        
        # 日期
        date_layout = QHBoxLayout()
        date_layout.addWidget(QLabel("日期:"))
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setMinimumHeight(35)
        date_layout.addWidget(self.date_edit)
        date_layout.addStretch()
        form_layout.addLayout(date_layout)
        
        # 类型
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("类型:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["收入", "支出"])
        self.type_combo.setMinimumHeight(35)
        self.type_combo.currentIndexChanged.connect(self.on_type_changed)
        type_layout.addWidget(self.type_combo)
        type_layout.addStretch()
        form_layout.addLayout(type_layout)
        
        # 金额
        amount_layout = QHBoxLayout()
        amount_layout.addWidget(QLabel("金额:"))
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0.01, 9999999.99)
        self.amount_spin.setDecimals(2)
        self.amount_spin.setMinimumHeight(35)
        self.amount_spin.setPrefix("¥ ")
        amount_layout.addWidget(self.amount_spin)
        amount_layout.addStretch()
        form_layout.addLayout(amount_layout)
        
        # 标签
        tags_layout = QVBoxLayout()
        tags_layout.addWidget(QLabel("标签:"))
        
        # 标签列表
        self.tags_list = QListWidget()
        self.tags_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.tags_list.setMaximumHeight(150)
        tags_layout.addWidget(self.tags_list)
        
        # 添加新标签
        new_tag_layout = QHBoxLayout()
        self.new_tag_edit = QLineEdit()
        self.new_tag_edit.setPlaceholderText("输入新标签名称...")
        new_tag_layout.addWidget(self.new_tag_edit)
        
        add_tag_btn = QPushButton("+ 添加")
        add_tag_btn.clicked.connect(self.on_add_tag)
        new_tag_layout.addWidget(add_tag_btn)
        
        tags_layout.addLayout(new_tag_layout)
        form_layout.addLayout(tags_layout)
        
        # 备注
        note_layout = QVBoxLayout()
        note_layout.addWidget(QLabel("备注:"))
        self.note_edit = QTextEdit()
        self.note_edit.setMaximumHeight(100)
        note_layout.addWidget(self.note_edit)
        form_layout.addLayout(note_layout)
        
        form_layout.addStretch()
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        self.new_btn = QPushButton("➕ 新建")
        self.new_btn.setMinimumHeight(40)
        self.new_btn.clicked.connect(self.on_new_transaction)
        button_layout.addWidget(self.new_btn)
        
        self.save_btn = QPushButton("💾 保存")
        self.save_btn.setMinimumHeight(40)
        self.save_btn.setStyleSheet("background-color: #0078d4; color: white;")
        self.save_btn.clicked.connect(self.on_save_transaction)
        button_layout.addWidget(self.save_btn)
        
        self.delete_btn = QPushButton("🗑️ 删除")
        self.delete_btn.setMinimumHeight(40)
        self.delete_btn.setStyleSheet("background-color: #d13438; color: white;")
        self.delete_btn.clicked.connect(self.on_delete_transaction)
        button_layout.addWidget(self.delete_btn)
        
        form_layout.addLayout(button_layout)
        
        splitter.addWidget(form_group)
        
        # 设置分割比例
        splitter.setSizes([600, 400])
        
        main_layout.addWidget(splitter)
    
    def on_type_changed(self, index):
        # 更新标签列表
        self.refresh_tags_list()
    
    def refresh_tags_list(self):
        self.tags_list.clear()
        trans_type = "income" if self.type_combo.currentText() == "收入" else "expense"
        tags = db_manager.get_all_tags(trans_type)
        
        for tag in tags:
            item = QListWidgetItem(tag['name'])
            item.setData(Qt.ItemDataRole.UserRole, tag['id'])
            self.tags_list.addItem(item)
    
    def refresh_data(self):
        # 获取筛选条件
        type_filter = self.type_filter.currentText()
        start_date = self.start_date.date().toString("yyyy-MM-dd")
        end_date = self.end_date.date().toString("yyyy-MM-dd")
        
        # 转换类型
        trans_type = None
        if type_filter == "收入":
            trans_type = "income"
        elif type_filter == "支出":
            trans_type = "expense"
        
        # 获取数据
        transactions = db_manager.get_transactions(start_date, end_date, trans_type)
        
        # 统计
        total_income = 0
        total_expense = 0
        
        for t in transactions:
            if t['type'] == 'income':
                total_income += t['amount']
            else:
                total_expense += t['amount']
        
        # 更新统计标签
        self.stats_label.setText(
            f"总收入: ¥{total_income:.2f} | 总支出: ¥{total_expense:.2f} | 结余: ¥{total_income - total_expense:.2f}"
        )
        
        # 更新表格
        self.transaction_table.setRowCount(len(transactions))
        
        for row, trans in enumerate(transactions):
            # ID
            id_item = QTableWidgetItem(str(trans['id']))
            id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.transaction_table.setItem(row, 0, id_item)
            
            # 日期
            date_item = QTableWidgetItem(trans['date'])
            date_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.transaction_table.setItem(row, 1, date_item)
            
            # 类型
            type_text = "收入" if trans['type'] == 'income' else "支出"
            type_item = QTableWidgetItem(type_text)
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            if trans['type'] == 'income':
                type_item.setForeground(QBrush(QColor("#00b894")))
            else:
                type_item.setForeground(QBrush(QColor("#d63031")))
            
            self.transaction_table.setItem(row, 2, type_item)
            
            # 金额
            amount_item = QTableWidgetItem(f"¥{trans['amount']:.2f}")
            amount_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.transaction_table.setItem(row, 3, amount_item)
            
            # 标签
            tags_text = ", ".join(trans['tags']) if trans['tags'] else ""
            tags_item = QTableWidgetItem(tags_text)
            self.transaction_table.setItem(row, 4, tags_item)
            
            # 备注
            note_item = QTableWidgetItem(trans['note'])
            self.transaction_table.setItem(row, 5, note_item)
            
            # 操作按钮（使用文本表示）
            action_item = QTableWidgetItem("点击编辑")
            action_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            action_item.setForeground(QBrush(QColor("#0078d4")))
            self.transaction_table.setItem(row, 6, action_item)
        
        # 刷新标签列表
        self.refresh_tags_list()
        
        # 清空表单
        self.on_new_transaction()
    
    def on_table_item_clicked(self, item):
        row = item.row()
        id_item = self.transaction_table.item(row, 0)
        if id_item:
            trans_id = int(id_item.text())
            self.load_transaction(trans_id)
    
    def load_transaction(self, trans_id):
        trans = db_manager.get_transaction_by_id(trans_id)
        if not trans:
            return
        
        self.current_transaction_id = trans_id
        
        # 设置日期
        date_parts = list(map(int, trans['date'].split('-')))
        self.date_edit.setDate(QDate(date_parts[0], date_parts[1], date_parts[2]))
        
        # 设置类型
        type_index = 0 if trans['type'] == 'income' else 1
        self.type_combo.setCurrentIndex(type_index)
        
        # 刷新标签列表（根据类型）
        self.refresh_tags_list()
        
        # 设置金额
        self.amount_spin.setValue(trans['amount'])
        
        # 选中标签
        for i in range(self.tags_list.count()):
            item = self.tags_list.item(i)
            if item.text() in trans['tags']:
                item.setSelected(True)
            else:
                item.setSelected(False)
        
        # 设置备注
        self.note_edit.setPlainText(trans['note'])
    
    def on_new_transaction(self):
        self.current_transaction_id = None
        self.date_edit.setDate(QDate.currentDate())
        self.type_combo.setCurrentIndex(1)  # 默认支出
        self.amount_spin.setValue(0.0)
        self.refresh_tags_list()
        self.tags_list.clearSelection()
        self.note_edit.clear()
    
    def on_add_tag(self):
        tag_name = self.new_tag_edit.text().strip()
        if not tag_name:
            QMessageBox.warning(self, "警告", "标签名称不能为空！")
            return
        
        trans_type = "income" if self.type_combo.currentText() == "收入" else "expense"
        tag_id = db_manager.add_tag(tag_name, trans_type)
        
        if tag_id:
            QMessageBox.information(self, "成功", f"标签 '{tag_name}' 添加成功！")
            self.new_tag_edit.clear()
            self.refresh_tags_list()
        else:
            QMessageBox.warning(self, "警告", f"标签 '{tag_name}' 已存在！")
    
    def on_save_transaction(self):
        date_str = self.date_edit.date().toString("yyyy-MM-dd")
        amount = self.amount_spin.value()
        trans_type = "income" if self.type_combo.currentText() == "收入" else "expense"
        
        # 获取选中的标签
        tags = []
        for item in self.tags_list.selectedItems():
            tags.append(item.text())
        
        note = self.note_edit.toPlainText().strip()
        
        # 验证
        if amount <= 0:
            QMessageBox.warning(self, "警告", "金额必须大于0！")
            return
        
        if not tags:
            reply = QMessageBox.question(
                self,
                "确认",
                "未选择标签，是否继续保存？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                return
        
        try:
            if self.current_transaction_id:
                # 更新
                db_manager.update_transaction(
                    self.current_transaction_id,
                    date_str, amount, trans_type, tags, note
                )
                QMessageBox.information(self, "成功", "记录更新成功！")
            else:
                # 新增
                db_manager.add_transaction(date_str, amount, trans_type, tags, note)
                QMessageBox.information(self, "成功", "记录添加成功！")
            
            # 刷新数据
            self.refresh_data()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败：{str(e)}")
    
    def on_delete_transaction(self):
        if not self.current_transaction_id:
            QMessageBox.warning(self, "警告", "请先选择要删除的记录！")
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            "确定要删除这条记录吗？此操作不可撤销。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                db_manager.delete_transaction(self.current_transaction_id)
                QMessageBox.information(self, "成功", "记录已删除！")
                self.refresh_data()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除失败：{str(e)}")
