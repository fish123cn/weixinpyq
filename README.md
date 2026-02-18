# 微信朋友圈自动点赞工具

## 文件说明

| 文件 | 说明 |
|------|------|
| `smart_like_ocr.py` | 主程序（OCR增强版）✅ |
| `window_finder.py` | 窗口查找工具（可选） |
| `requirements.txt` | 依赖列表 |
| `comment_button_template.png` | 评论按钮模板 |
| `like_button_template.png` | 赞按钮模板（可选） |
| `smart_like_config.json` | 配置文件（自动生成） |
| `window_config.json` | 窗口配置（自动生成） |

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用步骤

### 1. 训练（首次使用）

```bash
python smart_like_ocr.py
```

选择 `1. 训练模板`：
- 框选评论按钮（两个点）
- 输入你的用户名（默认"很棒的"）

### 2. 自动点赞

```bash
python smart_like_ocr.py
```

选择 `2. 自动点赞`：
- 切换到朋友圈窗口
- 程序会自动点赞

## 功能特性

✅ **OCR 检测** - 检测你的用户名，避免重复点赞  
✅ **小幅度滚动** - 每次滚100像素，不会跳过  
✅ **只检测朋友圈窗口** - 不会被终端文字干扰  
✅ **自动停止** - 连续多次无新内容就停止  
✅ **按回车点赞** - 点击评论按钮后直接按回车，不用找赞按钮  

## 安全提示

- **紧急停止**：快速将鼠标移动到屏幕左上角
- **Ctrl+C**：在终端按 Ctrl+C 也可中断
