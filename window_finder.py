import win32gui
import json
import os


class WindowFinder:
    @staticmethod
    def list_all_visible_windows():
        windows = []
        
        def enum_callback(hwnd, results):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title:
                    class_name = win32gui.GetClassName(hwnd)
                    rect = win32gui.GetWindowRect(hwnd)
                    results.append({
                        'hwnd': hwnd,
                        'title': title,
                        'class_name': class_name,
                        'rect': rect
                    })
            return True
        
        win32gui.EnumWindows(enum_callback, windows)
        return windows
    
    @staticmethod
    def print_windows(windows):
        print("\n所有可见窗口列表:")
        print("-" * 80)
        print(f"{'#':<4} {'标题':<40} {'类名':<20} {'位置/大小'}")
        print("-" * 80)
        
        for idx, win in enumerate(windows):
            rect = win['rect']
            size_str = f"({rect[0]},{rect[1]}) {rect[2]-rect[0]}x{rect[3]-rect[1]}"
            title = win['title'][:38] + ".." if len(win['title']) > 38 else win['title']
            class_name = win['class_name'][:18] + ".." if len(win['class_name']) > 18 else win['class_name']
            print(f"{idx+1:<4} {title:<40} {class_name:<20} {size_str}")
    
    @staticmethod
    def find_windows_by_title(keywords):
        all_windows = WindowFinder.list_all_visible_windows()
        matched = []
        
        if isinstance(keywords, str):
            keywords = [keywords]
        
        for win in all_windows:
            for keyword in keywords:
                if keyword.lower() in win['title'].lower():
                    matched.append(win)
                    break
        
        return matched
    
    @staticmethod
    def interactive_select_window(priority_keywords=None):
        if priority_keywords:
            matched = WindowFinder.find_windows_by_title(priority_keywords)
            if matched:
                print(f"\n找到 {len(matched)} 个可能的窗口:")
                for idx, win in enumerate(matched):
                    print(f"  {idx+1}. {win['title']}")
                
                choice = input("\n是否使用这些窗口中的一个？(y/n, 或输入编号): ").strip()
                
                if choice.lower() == 'y' and len(matched) == 1:
                    return matched[0]['hwnd']
                elif choice.isdigit():
                    idx = int(choice) - 1
                    if 0 <= idx < len(matched):
                        return matched[idx]['hwnd']
        
        all_windows = WindowFinder.list_all_visible_windows()
        WindowFinder.print_windows(all_windows)
        
        while True:
            choice = input("\n请输入窗口编号(1-{}), 或输入 'q' 退出: ".format(len(all_windows))).strip()
            
            if choice.lower() == 'q':
                return None
            
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(all_windows):
                    return all_windows[idx]['hwnd']
            
            print("无效选择，请重试")
    
    @staticmethod
    def save_window_config(hwnd, config_file='window_config.json'):
        title = win32gui.GetWindowText(hwnd)
        rect = win32gui.GetWindowRect(hwnd)
        class_name = win32gui.GetClassName(hwnd)
        
        config = {
            'target_window_title': title,
            'target_window_class': class_name,
            'last_window_rect': rect
        }
        
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        print(f"窗口配置已保存到 {config_file}")
        return config
    
    @staticmethod
    def load_window_config(config_file='window_config.json'):
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return None


def main():
    print("="*80)
    print("微信朋友圈窗口查找工具")
    print("="*80)
    
    print("\n正在扫描窗口...")
    
    hwnd = WindowFinder.interactive_select_window(['朋友圈', '微信'])
    
    if hwnd:
        title = win32gui.GetWindowText(hwnd)
        print(f"\n已选择窗口: {title}")
        
        save_choice = input("是否保存此窗口配置？(y/n): ").strip().lower()
        if save_choice == 'y':
            config = WindowFinder.save_window_config(hwnd)
            
            print("\n现在更新 config.json...")
            import shutil
            if os.path.exists('config.json'):
                shutil.copy('config.json', 'config.json.backup')
                print("已备份原配置文件为 config.json.backup")
            
            with open('config.json', 'r', encoding='utf-8') as f:
                main_config = json.load(f)
            
            main_config['target_window_title'] = title
            with open('config.json', 'w', encoding='utf-8') as f:
                json.dump(main_config, f, ensure_ascii=False, indent=2)
            
            print("config.json 已更新！")
    else:
        print("未选择窗口")


if __name__ == '__main__':
    main()
