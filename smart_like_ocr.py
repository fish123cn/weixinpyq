import json
import time
import os
import cv2
import numpy as np
from PIL import Image, ImageGrab
import pyautogui
import win32gui
from typing import Tuple, Optional, List, Set

print("第一次使用，务必在'smart_like_ocr.py'里的第30行，'很棒的'修改成自己的微信用户名！")
try:
    from paddleocr import PaddleOCR
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print("提示: PaddleOCR 未安装，将使用模板匹配模式，这个模式真的不稳定！请务必安装PaddleOCR！")
    print("安装命令: pip install paddleocr paddlepaddle")


class SmartWeChatLiker:
    def __init__(self):
        self.config_file = 'smart_like_config.json'
        self.config = {
            'similarity_threshold': 0.7,
            'scroll_pause': 0.6,
            'click_pause': 0.5,
            'max_scrolls': 2147483640,
            'scroll_distance': 300,
            'my_username': '很棒的', #请修改为你的微信昵称
            'use_ocr': True
        }
        
        self.template = None
        self.ocr = None
        self.target_hwnd = None
        self.window_rect = None
        
        self.like_count = 0
        self.processed_buttons = set()
        
        self.load_config()
        
        if OCR_AVAILABLE and self.config.get('use_ocr', True):
            try:
                print("正在加载OCR引擎...")
                self.ocr = PaddleOCR(use_angle_cls=True, lang='ch', show_log=False)
                print("✓ OCR引擎加载成功")
            except Exception as e:
                print(f"OCR引擎加载失败: {e}")
                self.ocr = None
    
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    self.config.update(saved)
            except:
                pass
    
    def save_config(self):
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
        print(f"配置已保存到 {self.config_file}")
    
    def find_window(self) -> bool:
        window_config_file = 'window_config.json'
        extra_keywords = ['朋友圈', '微信']
        
        if os.path.exists(window_config_file):
            try:
                with open(window_config_file, 'r', encoding='utf-8') as f:
                    saved_config = json.load(f)
                    if 'target_window_title' in saved_config:
                        extra_keywords.insert(0, saved_config['target_window_title'])
            except:
                pass
        
        def enum_callback(hwnd, results):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                for keyword in extra_keywords:
                    if keyword in title:
                        results.append((hwnd, title))
                        break
            return True
        
        results = []
        win32gui.EnumWindows(enum_callback, results)
        
        if results:
            self.target_hwnd, window_title = results[0]
            self.window_rect = win32gui.GetWindowRect(self.target_hwnd)
            print(f"找到窗口: {window_title}")
            return True
        
        print("未找到朋友圈窗口！请先运行 window_finder.py")
        return False
    
    def activate_window(self) -> bool:
        try:
            win32gui.SetForegroundWindow(self.target_hwnd)
            time.sleep(0.5)
            return True
        except:
            return False
    
    def capture_screen(self) -> np.ndarray:
        try:
            import ctypes
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except:
                pass
        except:
            pass
        
        full_screen = ImageGrab.grab()
        return cv2.cvtColor(np.array(full_screen), cv2.COLOR_RGB2BGR)
    
    def load_templates(self):
        if os.path.exists('comment_button_template.png'):
            self.template = cv2.imread('comment_button_template.png')
            print("✓ 已加载评论按钮模板")
            return True
        return False
    
    def find_buttons(self, screen: np.ndarray, template: np.ndarray, threshold: float = None) -> List[Tuple[int, int, int, int]]:
        if threshold is None:
            threshold = self.config['similarity_threshold']
        
        if len(template.shape) == 3:
            template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        else:
            template_gray = template
        
        if len(screen.shape) == 3:
            screen_gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        else:
            screen_gray = screen
        
        result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
        locations = np.where(result >= threshold)
        
        matches = []
        h, w = template_gray.shape
        
        for pt in zip(*locations[::-1]):
            matches.append((pt[0], pt[1], w, h))
        
        matches = self._non_max_suppression(matches)
        return matches
    
    def _non_max_suppression(self, boxes: List[Tuple], overlap_thresh: float = 0.3) -> List[Tuple]:
        if len(boxes) == 0:
            return []
        
        boxes = sorted(boxes, key=lambda x: (x[0], x[1]), reverse=True)
        
        filtered = []
        for box in boxes:
            x1, y1, w, h = box
            should_add = True
            
            for existing in filtered:
                ex1, ey1, ew, eh = existing
                
                x_overlap = max(0, min(x1 + w, ex1 + ew) - max(x1, ex1))
                y_overlap = max(0, min(y1 + h, ey1 + eh) - max(y1, ey1))
                overlap_area = x_overlap * y_overlap
                
                area1 = w * h
                area2 = ew * eh
                
                if overlap_area > overlap_thresh * min(area1, area2):
                    should_add = False
                    break
            
            if should_add:
                filtered.append(box)
        
        return filtered
    
    def detect_username(self, screen: np.ndarray) -> Tuple[bool, List[Tuple]]:
        username = self.config['my_username']
        
        if not self.ocr:
            return False, []
        
        try:
            result = self.ocr.ocr(screen, cls=True)
            
            if not result or not result[0]:
                return False, []
            
            found_positions = []
            
            for line in result[0]:
                text = line[1][0]
                confidence = line[1][1]
                box = line[0]
                
                if username in text:
                    center_x = int((box[0][0] + box[2][0]) / 2)
                    center_y = int((box[0][1] + box[2][1]) / 2)
                    found_positions.append((center_x, center_y))
                    print(f"  检测到用户名 '{text}' 在位置 ({center_x}, {center_y})")
            
            return len(found_positions) > 0, found_positions
            
        except Exception as e:
            print(f"OCR检测出错: {e}")
            return False, []
    
    def train_template(self):
        print("="*60)
        print("  模板训练模式")
        print("="*60)
        
        print("\n请切换到朋友圈，找到一个清晰的评论按钮（两个点）...")
        for i in range(5, 0, -1):
            print(f"{i}...", end='', flush=True)
            time.sleep(1)
        print("\n")
        
        screen = self.capture_screen()
        
        print("\n现在请用鼠标框选评论按钮区域:")
        print("1. 在弹出的窗口中按住鼠标左键拖动")
        print("2. 松开完成框选")
        print("3. 按 's' 键保存")
        print("4. 按 'r' 键重新选择")
        print("5. 按 'q' 或 ESC 退出\n")
        
        ref_point = []
        cropping = False
        temp_screen = screen.copy()
        display_screen = screen.copy()
        
        def mouse_callback(event, x, y, flags, param):
            nonlocal ref_point, cropping, temp_screen
            
            if event == cv2.EVENT_LBUTTONDOWN:
                ref_point = [(x, y)]
                cropping = True
            elif event == cv2.EVENT_MOUSEMOVE:
                if cropping:
                    temp_screen = display_screen.copy()
                    if ref_point:
                        cv2.rectangle(temp_screen, ref_point[0], (x, y), (0, 255, 0), 2)
            elif event == cv2.EVENT_LBUTTONUP:
                if cropping:
                    ref_point.append((x, y))
                    cropping = False
                    temp_screen = display_screen.copy()
                    cv2.rectangle(temp_screen, ref_point[0], ref_point[1], (0, 255, 0), 2)
        
        cv2.namedWindow("Select Template - Press 's' to save")
        cv2.setMouseCallback("Select Template - Press 's' to save", mouse_callback)
        
        template_saved = False
        
        while True:
            cv2.imshow("Select Template - Press 's' to save", temp_screen)
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('s'):
                if len(ref_point) == 2:
                    x1, y1 = ref_point[0]
                    x2, y2 = ref_point[1]
                    
                    x_min = min(x1, x2)
                    y_min = min(y1, y2)
                    x_max = max(x1, x2)
                    y_max = max(y1, y2)
                    
                    if x_max - x_min > 10 and y_max - y_min > 10:
                        self.template = screen[y_min:y_max, x_min:x_max]
                        
                        template_file = 'comment_button_template.png'
                        cv2.imwrite(template_file, self.template)
                        print(f"✓ 评论按钮模板已保存: {template_file}")
                        
                        template_saved = True
                        break
                    else:
                        print("选择区域太小，请重新选择")
                else:
                    print("请先框选一个区域")
            
            elif key == ord('r'):
                ref_point = []
                cropping = False
                temp_screen = display_screen.copy()
                print("已重置，请重新框选")
            
            elif key == 27 or key == ord('q'):
                print("取消")
                break
        
        cv2.destroyAllWindows()
        
        if template_saved:
            print("\n现在设置你的用户名（用于检测滚动）")
            username_input = input(f"请输入你的微信用户名 (默认: '{self.config['my_username']}'): ").strip()
            if username_input:
                self.config['my_username'] = username_input
            
            self.save_config()
            print("\n训练完成！")
    
    def auto_like(self):
        print("="*60)
        print("  智能自动点赞模式")
        print("="*60)
        print(f"我的用户名: {self.config['my_username']}")
        print(f"OCR模式: {'启用' if self.ocr else '禁用'}")
        print("提示: 将鼠标快速移到屏幕左上角可紧急停止\n")
        
        if not self.find_window():
            return
        
        if not self.load_templates():
            print("错误: 没有找到模板！请先运行训练模式")
            return
        
        input("准备好了吗？按回车键继续...")
        
        print("\n请切换到朋友圈窗口...")
        for i in range(4, 0, -1):
            print(f"{i}...", end='', flush=True)
            time.sleep(1)
        print("开始！\n")
        
        left, top, right, bottom = self.window_rect
        print(f"朋友圈窗口区域: ({left}, {top}) - ({right}, {bottom})")
        
        scroll_count = 0
        no_new_count = 0
        max_no_new = 3
        
        try:
            while scroll_count < self.config['max_scrolls']:
                print(f"\n{'='*60}")
                print(f"--- 第 {scroll_count + 1} 屏 ---")
                
                screen = self.capture_screen()
                
                if self.ocr:
                    print("\n检查朋友圈窗口中是否有我的用户名...")
                    
                    try:
                        if left >= 0 and top >= 0 and right > left and bottom > top:
                            window_region = screen[top:bottom, left:right]
                            has_my_name, name_positions = self.detect_username(window_region)
                        else:
                            print("警告: 窗口坐标无效，使用全屏检测")
                            has_my_name, name_positions = self.detect_username(screen)
                    except:
                        print("警告: 无法裁剪窗口，使用全屏检测")
                        has_my_name, name_positions = self.detect_username(screen)
                    
                    if has_my_name:
                        print(f"✓ 检测到我的用户名，继续滚动...")
                        pyautogui.scroll(-self.config['scroll_distance'])
                        time.sleep(self.config['scroll_pause'])
                        scroll_count += 1
                        continue
                
                buttons = self.find_buttons(screen, self.template)
                buttons = sorted(buttons, key=lambda b: b[1])
                
                print(f"\n找到 {len(buttons)} 个评论按钮")
                
                new_likes = 0
                
                for btn in buttons:
                    x, y, w, h = btn
                    pos_key = f"{x}_{y}"
                    
                    if pos_key in self.processed_buttons:
                        continue
                    
                    screen_x = x + w // 2
                    screen_y = y + h // 2
                    
                    print(f"\n  点赞位置: ({screen_x}, {screen_y})")
                    
                    pyautogui.moveTo(screen_x, screen_y, duration=0.2)
                    time.sleep(0.3)
                    pyautogui.click()
                    time.sleep(0.4)
                    
                    print(f"    按回车键点赞...")
                    pyautogui.press('enter')
                    time.sleep(0.5)
                    
                    self.processed_buttons.add(pos_key)
                    self.like_count += 1
                    new_likes += 1
                    print(f"  ✓ 成功！累计: {self.like_count}")
                    
                    time.sleep(0.3)
                
                if new_likes == 0:
                    no_new_count += 1
                    print(f"\n未找到新内容 ({no_new_count}/{max_no_new})")
                    if no_new_count >= max_no_new:
                        print("\n可能已到达底部，停止点赞")
                        break
                else:
                    no_new_count = 0
                
                print(f"\n滚动屏幕 (距离: {self.config['scroll_distance']})...")
                pyautogui.scroll(-self.config['scroll_distance'])
                time.sleep(self.config['scroll_pause'])
                
                scroll_count += 1
                print(f"已滚动 {scroll_count} 次")
                
                self.processed_buttons.clear()
                
        except KeyboardInterrupt:
            print("\n用户停止")
        
        print(f"\n{'='*60}")
        print(f"完成！共点赞 {self.like_count} 条")
        print(f"滚动了 {scroll_count} 次")
        print(f"{'='*60}")


def main():
    print("="*60)
    print("  微信朋友圈智能点赞工具（OCR增强版）")
    print("="*60)
    print("\n请选择:")
    print("1. 训练模板（首次使用）")
    print("2. 自动点赞")
    
    choice = input("\n请选择 (1-2): ").strip()
    
    liker = SmartWeChatLiker()
    
    if choice == '1':
        liker.train_template()
    elif choice == '2':
        liker.auto_like()


if __name__ == '__main__':
    main()
