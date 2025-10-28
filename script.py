import sys
import random
import json
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QSpinBox, QPushButton, QComboBox, QTextEdit, 
                            QGraphicsView, QGraphicsScene, QGraphicsRectItem, QFileDialog,
                            QMessageBox, QSizePolicy)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QBrush, QPen, QColor, QPainter, QPixmap, QImage

class DotMatrixEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.rows = 16
        self.cols = 16
        self.cell_size = 20
        self.matrix = []
        self.dragging = False
        
        # 预设表情
        self.presets = {
            "笑脸": self.create_smile_matrix(),
            "哭脸": self.create_sad_matrix(),
            "爱心": self.create_heart_matrix(),
        }
        
        self.init_ui()
        self.init_matrix()
        
    def init_ui(self):
        self.setWindowTitle("高性能点阵表情编辑器 (PyQt5)")
        self.setGeometry(100, 100, 1000, 800)
        
        # 中央窗口
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # 控制面板
        control_layout = QHBoxLayout()
        
        # 网格设置
        control_layout.addWidget(QLabel("行数:"))
        self.rows_spin = QSpinBox()
        self.rows_spin.setRange(4, 240)
        self.rows_spin.setValue(self.rows)
        self.rows_spin.valueChanged.connect(self.on_grid_changed)
        control_layout.addWidget(self.rows_spin)
        
        control_layout.addWidget(QLabel("列数:"))
        self.cols_spin = QSpinBox()
        self.cols_spin.setRange(4, 240)
        self.cols_spin.setValue(self.cols)
        self.cols_spin.valueChanged.connect(self.on_grid_changed)
        control_layout.addWidget(self.cols_spin)
        
        control_layout.addWidget(QLabel("格子大小:"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(5, 50)
        self.size_spin.setValue(self.cell_size)
        self.size_spin.valueChanged.connect(self.on_cell_size_changed)
        control_layout.addWidget(self.size_spin)
        
        # 工具按钮
        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(self.clear_matrix)
        control_layout.addWidget(self.clear_btn)
        
        self.random_btn = QPushButton("随机")
        self.random_btn.clicked.connect(self.random_matrix)
        control_layout.addWidget(self.random_btn)
        
        self.invert_btn = QPushButton("反转")
        self.invert_btn.clicked.connect(self.invert_matrix)
        control_layout.addWidget(self.invert_btn)
        
        # 预设表情
        control_layout.addWidget(QLabel("预设:"))
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(list(self.presets.keys()))
        control_layout.addWidget(self.preset_combo)
        
        self.load_preset_btn = QPushButton("加载预设")
        self.load_preset_btn.clicked.connect(self.load_preset)
        control_layout.addWidget(self.load_preset_btn)
        
        # 图片导入按钮
        self.import_image_btn = QPushButton("导入图片")
        self.import_image_btn.clicked.connect(self.import_image)
        control_layout.addWidget(self.import_image_btn)
        
        # 阈值设置
        control_layout.addWidget(QLabel("阈值:"))
        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(0, 255)
        self.threshold_spin.setValue(128)
        control_layout.addWidget(self.threshold_spin)
        
        layout.addLayout(control_layout)
        
        # 图形视图
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing, False)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # 绑定鼠标事件
        self.view.mousePressEvent = self.view_mouse_press
        self.view.mouseMoveEvent = self.view_mouse_move
        self.view.mouseReleaseEvent = self.view_mouse_release
        
        layout.addWidget(self.view)
        
        # 底部面板
        bottom_layout = QHBoxLayout()
        
        self.generate_btn = QPushButton("生成代码")
        self.generate_btn.clicked.connect(self.generate_code)
        bottom_layout.addWidget(self.generate_btn)
        
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_matrix)
        bottom_layout.addWidget(self.save_btn)
        
        self.load_btn = QPushButton("加载")
        self.load_btn.clicked.connect(self.load_matrix)
        bottom_layout.addWidget(self.load_btn)
        
        layout.addLayout(bottom_layout)
        
        # 代码显示
        self.code_text = QTextEdit()
        self.code_text.setMaximumHeight(200)
        layout.addWidget(self.code_text)
    
    def init_matrix(self):
        """初始化矩阵数据"""
        self.matrix = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.draw_grid()
    
    def on_grid_changed(self):
        """网格尺寸改变"""
        self.rows = self.rows_spin.value()
        self.cols = self.cols_spin.value()
        self.init_matrix()
    
    def on_cell_size_changed(self):
        """格子大小改变"""
        self.cell_size = self.size_spin.value()
        self.draw_grid()
    
    def draw_grid(self):
        """绘制网格 - 使用QGraphicsScene优化性能"""
        self.scene.clear()
        
        # 添加边界检查，防止矩阵维度不匹配
        for row in range(min(self.rows, len(self.matrix))):
            for col in range(min(self.cols, len(self.matrix[row]))):
                x = col * self.cell_size
                y = row * self.cell_size
                
                rect = QGraphicsRectItem(x, y, self.cell_size, self.cell_size)
                
                if self.matrix[row][col]:
                    rect.setBrush(QBrush(Qt.black))
                else:
                    rect.setBrush(QBrush(Qt.white))
                
                rect.setPen(QPen(Qt.gray))
                rect.setData(0, row)
                rect.setData(1, col)
                
                self.scene.addItem(rect)
        
        self.scene.setSceneRect(0, 0, 
                               self.cols * self.cell_size, 
                               self.rows * self.cell_size)
    
    def get_cell_from_pos(self, pos):
        """从位置获取单元格坐标"""
        scene_pos = self.view.mapToScene(pos)
        col = int(scene_pos.x() // self.cell_size)
        row = int(scene_pos.y() // self.cell_size)
        
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return row, col
        return None, None
    
    def view_mouse_press(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            row, col = self.get_cell_from_pos(event.pos())
            if row is not None and col is not None:
                self.dragging = True
                self.matrix[row][col] = 1 - self.matrix[row][col]
                self.draw_grid()
    
    def view_mouse_move(self, event):
        """鼠标移动事件"""
        if self.dragging and event.buttons() & Qt.LeftButton:
            row, col = self.get_cell_from_pos(event.pos())
            if row is not None and col is not None:
                self.matrix[row][col] = 1
                self.draw_grid()
    
    def view_mouse_release(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton:
            self.dragging = False
    
    def clear_matrix(self):
        """清空矩阵"""
        self.init_matrix()
    
    def random_matrix(self):
        """随机生成矩阵"""
        for row in range(self.rows):
            for col in range(self.cols):
                self.matrix[row][col] = random.randint(0, 1)
        self.draw_grid()
    
    def invert_matrix(self):
        """反转矩阵"""
        self.matrix = [[1 - cell for cell in row] for row in self.matrix]
        self.draw_grid()
    
    def create_smile_matrix(self):
        """创建笑脸矩阵"""
        return [
            [0,0,0,0,0,0,0,0],
            [0,1,1,0,0,1,1,0],
            [0,1,1,0,0,1,1,0],
            [0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0],
            [0,1,0,0,0,0,1,0],
            [0,0,1,1,1,1,0,0],
            [0,0,0,0,0,0,0,0]
        ]
    
    def create_sad_matrix(self):
        """创建哭脸矩阵"""
        return [
            [0,0,0,0,0,0,0,0],
            [0,1,1,0,0,1,1,0],
            [0,1,1,0,0,1,1,0],
            [0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0],
            [0,0,1,1,1,1,0,0],
            [0,1,0,0,0,0,1,0],
            [0,0,0,0,0,0,0,0]
        ]
    
    def create_heart_matrix(self):
        """创建爱心矩阵"""
        return [
            [0,0,0,0,0,0,0,0],
            [0,0,1,1,1,1,0,0],
            [0,1,1,1,1,1,1,0],
            [0,1,1,1,1,1,1,0],
            [0,0,1,1,1,1,0,0],
            [0,0,0,1,1,0,0,0],
            [0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0]
        ]
    
    def load_preset(self):
        """加载预设表情"""
        preset_name = self.preset_combo.currentText()
        if preset_name in self.presets:
            preset_matrix = self.presets[preset_name]
            
            # 临时断开信号连接，避免触发on_grid_changed
            self.rows_spin.blockSignals(True)
            self.cols_spin.blockSignals(True)
            
            self.rows = len(preset_matrix)
            self.cols = len(preset_matrix[0])
            self.rows_spin.setValue(self.rows)
            self.cols_spin.setValue(self.cols)
            self.matrix = [row[:] for row in preset_matrix]
            
            # 重新连接信号
            self.rows_spin.blockSignals(False)
            self.cols_spin.blockSignals(False)
            
            self.draw_grid()
    
    def import_image(self):
        """导入图片并转换为点阵"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", 
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)")
        
        if filename:
            try:
                # 读取图片
                img = cv2.imread(filename)
                if img is None:
                    QMessageBox.warning(self, "错误", "无法读取图片文件")
                    return
                
                # 转换为灰度图
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                
                # 获取阈值
                threshold = self.threshold_spin.value()
                
                # 缩放图片到当前网格尺寸
                resized = cv2.resize(gray, (self.cols, self.rows), interpolation=cv2.INTER_AREA)
                
                # 二值化处理
                _, binary = cv2.threshold(resized, threshold, 1, cv2.THRESH_BINARY_INV)
                
                # 转换为矩阵
                new_matrix = binary.tolist()
                
                # 更新矩阵
                self.matrix = new_matrix
                self.draw_grid()
                
                QMessageBox.information(self, "成功", "图片已成功导入并转换为点阵")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入图片失败: {str(e)}")
    
    def generate_code(self):
        """生成代码"""
        python_code = "matrix = [\n"
        for row in self.matrix:
            python_code += f"    {row},\n"
        python_code += "]"
        
        arduino_code = f"byte matrix[{self.rows}][{self.cols}] = {{\n"
        for row in self.matrix:
            arduino_code += "    {" + ", ".join(map(str, row)) + "},\n"
        arduino_code += "};"
        
        full_code = f"""# Python 格式
{python_code}

# Arduino C++ 格式
{arduino_code}"""
        
        self.code_text.setPlainText(full_code)
    
    def save_matrix(self):
        """保存矩阵"""
        filename, _ = QFileDialog.getSaveFileName(
            self, "保存表情", "", "JSON Files (*.json)")
        
        if filename:
            data = {
                "rows": self.rows,
                "cols": self.cols,
                "matrix": self.matrix
            }
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2)
                QMessageBox.information(self, "成功", f"表情已保存到: {filename}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")
    
    def load_matrix(self):
        """加载矩阵"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "加载表情", "", "JSON Files (*.json)")
        
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 临时断开信号连接
                self.rows_spin.blockSignals(True)
                self.cols_spin.blockSignals(True)
                
                self.rows = data["rows"]
                self.cols = data["cols"]
                self.matrix = data["matrix"]
                
                self.rows_spin.setValue(self.rows)
                self.cols_spin.setValue(self.cols)
                
                # 重新连接信号
                self.rows_spin.blockSignals(False)
                self.cols_spin.blockSignals(False)
                
                self.draw_grid()
                
                QMessageBox.information(self, "成功", f"表情已从 {filename} 加载")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载失败: {str(e)}")

def main():
    app = QApplication(sys.argv)
    editor = DotMatrixEditor()
    editor.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
