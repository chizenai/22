import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QStackedWidget, QStatusBar, QMessageBox,
    QLabel, QFrame
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QIcon, QAction
from config import APP_NAME, APP_VERSION
from gui.transactions_widget import TransactionsWidget
from gui.statistics_widget import StatisticsWidget
from gui.budget_widget import BudgetWidget
from gui.charts_widget import ChartsWidget

class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setMinimumSize(1200, 800)
        
        self.init_ui()
        self.create_menu_bar()
    
    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 左侧导航栏
        nav_frame = QFrame()
        nav_frame.setFixedWidth(200)
        nav_frame.setStyleSheet("""
            QFrame {
                background-color: #f5f5f5;
                border-right: 1px solid #e0e0e0;
            }
        """)
        
        nav_layout = QVBoxLayout(nav_frame)
        nav_layout.setContentsMargins(10, 20, 10, 20)
        nav_layout.setSpacing(10)
        
        # 标题
        title_label = QLabel(APP_NAME)
        title_label.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav_layout.addWidget(title_label)
        
        version_label = QLabel(f"版本 {APP_VERSION}")
        version_label.setFont(QFont("Microsoft YaHei", 9))
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet("color: #888;")
        nav_layout.addWidget(version_label)
        
        nav_layout.addSpacing(20)
        
        # 导航按钮
        self.nav_buttons = []
        
        nav_items = [
            ("收支记录", "💰"),
            ("分类统计", "📊"),
            ("预算管理", "💵"),
            ("数据图表", "📈")
        ]
        
        for i, (text, icon) in enumerate(nav_items):
            btn = QPushButton(f"{icon} {text}")
            btn.setFont(QFont("Microsoft YaHei", 11))
            btn.setMinimumHeight(50)
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding-left: 15px;
                    border: none;
                    border-radius: 5px;
                    background-color: transparent;
                }
                QPushButton:hover {
                    background-color: #e0e0e0;
                }
                QPushButton:checked {
                    background-color: #0078d4;
                    color: white;
                }
            """)
            btn.clicked.connect(lambda checked, index=i: self.on_nav_clicked(index))
            nav_layout.addWidget(btn)
            self.nav_buttons.append(btn)
        
        # 底部间距
        nav_layout.addStretch()
        
        main_layout.addWidget(nav_frame)
        
        # 右侧内容区域
        self.stacked_widget = QStackedWidget()
        
        # 添加各个功能页面
        self.transactions_widget = TransactionsWidget()
        self.statistics_widget = StatisticsWidget()
        self.budget_widget = BudgetWidget()
        self.charts_widget = ChartsWidget()
        
        self.stacked_widget.addWidget(self.transactions_widget)
        self.stacked_widget.addWidget(self.statistics_widget)
        self.stacked_widget.addWidget(self.budget_widget)
        self.stacked_widget.addWidget(self.charts_widget)
        
        main_layout.addWidget(self.stacked_widget)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
        
        # 默认选中第一个页面
        self.nav_buttons[0].setChecked(True)
        self.stacked_widget.setCurrentIndex(0)
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")
        
        # 退出动作
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu("工具(&T)")
        
        # 刷新数据
        refresh_action = QAction("刷新数据(&R)", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_all)
        tools_menu.addAction(refresh_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助(&H)")
        
        # 关于
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def on_nav_clicked(self, index):
        # 确保只有一个按钮被选中
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
        
        # 切换页面
        self.stacked_widget.setCurrentIndex(index)
        
        # 刷新当前页面
        self.refresh_current_page()
    
    def refresh_current_page(self):
        current_index = self.stacked_widget.currentIndex()
        if current_index == 0:
            self.transactions_widget.refresh_data()
        elif current_index == 1:
            self.statistics_widget.refresh_data()
        elif current_index == 2:
            self.budget_widget.refresh_data()
        elif current_index == 3:
            self.charts_widget.refresh_data()
    
    def refresh_all(self):
        self.transactions_widget.refresh_data()
        self.statistics_widget.refresh_data()
        self.budget_widget.refresh_data()
        self.charts_widget.refresh_data()
        self.status_bar.showMessage("数据已刷新")
    
    def show_about(self):
        QMessageBox.about(
            self,
            f"关于 {APP_NAME}",
            f"""
            <h3>{APP_NAME}</h3>
            <p>版本: {APP_VERSION}</p>
            <p>安全的个人财务管理工具</p>
            <p>功能特性:</p>
            <ul>
                <li>Fernet加密保护您的财务数据</li>
                <li>支持收支记录管理</li>
                <li>分类统计与数据可视化</li>
                <li>预算管理与超支预警</li>
            </ul>
            """
        )
    
    def closeEvent(self, event):
        reply = QMessageBox.question(
            self,
            "确认退出",
            "确定要退出程序吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            event.accept()
        else:
            event.ignore()
