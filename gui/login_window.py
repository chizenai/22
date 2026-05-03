import sys
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QWidget, QSpacerItem, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon
from core.database import db_manager
from gui.main_window import MainWindow
from config import APP_NAME

class LoginWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - 登录")
        self.setMinimumSize(450, 450)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        
        self.main_window = None
        self.init_ui()
        self.check_first_time()
    
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(40, 40, 40, 40)
        
        # 标题
        title_label = QLabel(APP_NAME)
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        # 副标题
        subtitle_label = QLabel("安全的个人财务管理工具")
        subtitle_label.setFont(QFont("Microsoft YaHei", 10))
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("color: #666;")
        main_layout.addWidget(subtitle_label)
        
        # 间距
        main_layout.addSpacing(20)
        
        # 密码标签
        self.password_label = QLabel("请输入主密码：")
        self.password_label.setFont(QFont("Microsoft YaHei", 11))
        main_layout.addWidget(self.password_label)
        
        # 密码输入框
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setFont(QFont("Microsoft YaHei", 12))
        self.password_input.setMinimumHeight(50)
        self.password_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #ccc;
                border-radius: 8px;
                padding: 8px 15px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 2px solid #0078d4;
                background-color: #f0f8ff;
            }
        """)
        self.password_input.returnPressed.connect(self.on_submit)
        main_layout.addWidget(self.password_input)
        
        # 确认密码输入框（首次设置时显示）
        self.confirm_password_label = QLabel("请确认密码：")
        self.confirm_password_label.setFont(QFont("Microsoft YaHei", 11))
        self.confirm_password_label.hide()
        main_layout.addWidget(self.confirm_password_label)
        
        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_input.setFont(QFont("Microsoft YaHei", 12))
        self.confirm_password_input.setMinimumHeight(50)
        self.confirm_password_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #ccc;
                border-radius: 8px;
                padding: 8px 15px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 2px solid #0078d4;
                background-color: #f0f8ff;
            }
        """)
        self.confirm_password_input.hide()
        self.confirm_password_input.returnPressed.connect(self.on_submit)
        main_layout.addWidget(self.confirm_password_input)
        
        # 间距
        main_layout.addSpacing(15)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)
        
        # 退出按钮
        self.cancel_button = QPushButton("退出")
        self.cancel_button.setFont(QFont("Microsoft YaHei", 11))
        self.cancel_button.setMinimumHeight(40)
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 5px;
                padding: 5px 20px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)
        
        # 登录/设置按钮
        self.submit_button = QPushButton("登录")
        self.submit_button.setFont(QFont("Microsoft YaHei", 11))
        self.submit_button.setMinimumHeight(40)
        self.submit_button.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 5px 20px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        self.submit_button.clicked.connect(self.on_submit)
        button_layout.addWidget(self.submit_button)
        
        main_layout.addLayout(button_layout)
        
        # 底部信息
        info_label = QLabel("提示：主密码用于加密您的财务数据，请妥善保管")
        info_label.setFont(QFont("Microsoft YaHei", 9))
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info_label.setStyleSheet("color: #888;")
        main_layout.addWidget(info_label)
        
        # 伸缩因子
        main_layout.addStretch()
    
    def check_first_time(self):
        if not db_manager.has_master_password():
            # 首次使用，需要设置主密码
            self.password_label.setText("请设置主密码：")
            self.confirm_password_label.show()
            self.confirm_password_input.show()
            self.submit_button.setText("设置密码")
            self.setWindowTitle(f"{APP_NAME} - 设置密码")
        else:
            # 已有密码，登录模式
            self.password_label.setText("请输入主密码：")
            self.confirm_password_label.hide()
            self.confirm_password_input.hide()
            self.submit_button.setText("登录")
            self.setWindowTitle(f"{APP_NAME} - 登录")
    
    def on_submit(self):
        password = self.password_input.text().strip()
        
        if not password:
            QMessageBox.warning(self, "警告", "密码不能为空！")
            return
        
        if not db_manager.has_master_password():
            # 设置密码模式
            confirm_password = self.confirm_password_input.text().strip()
            
            if password != confirm_password:
                QMessageBox.warning(self, "警告", "两次输入的密码不一致！")
                return
            
            if len(password) < 6:
                QMessageBox.warning(self, "警告", "密码长度至少为6位！")
                return
            
            try:
                db_manager.set_master_password(password)
                QMessageBox.information(self, "成功", "密码设置成功！请记住您的密码。")
                self.open_main_window()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"设置密码失败：{str(e)}")
        else:
            # 登录模式
            if db_manager.verify_master_password(password):
                self.open_main_window()
            else:
                QMessageBox.warning(self, "错误", "密码错误，请重新输入！")
                self.password_input.clear()
                self.password_input.setFocus()
    
    def open_main_window(self):
        self.main_window = MainWindow()
        self.main_window.show()
        self.accept()
