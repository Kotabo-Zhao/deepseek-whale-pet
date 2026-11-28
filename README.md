# 🐋 DeepSeek Whale-Chan Desktop Pet (DeepSeek 鲸鱼娘 Windows 11 桌面宠物)

一款专为 **Windows 11** 打造的开源二次元桌面宠物，角色采用社区人气 **DeepSeek 娘化「鲸鱼娘」** 形象（蓝色渐变长发、呆毛、鲸鱼头鳍发饰、蓝白水手服卫衣、大蓝白鲸尾），融合主流桌面宠物交互、养成陪伴、DeepSeek AI 大模型对话与桌面效率工具。

![DeepSeek 鲸鱼娘 6 状态立绘预览](assets/preview_sprites.png)

---

## 🔍 同类开源项目功能调研与吸收

在设计本项目的交互与功能架构前，调研了多个主流 Windows 桌面宠物开源项目并整合其核心亮点：

| 参考项目 | 核心特色 | 本项目吸收与优化 |
| :--- | :--- | :--- |
| [DyberPet](https://github.com/ChaozhongLiu/DyberPet) | 动画交互、养成数值、待办/番茄钟、**AI 为可选加分项**（离线同样完整可用） | 完整离线养成 + 可选接入 DeepSeek API，不填 Key 也能畅玩 |
| [WildxHV/desktop-pet](https://github.com/WildxHV/desktop-pet) | Shimeji 风格物理交互：单击摸头冒爱心、拎起拖拽与重力下落、**吸附活动窗口顶边** | 30fps 呼吸/漂浮/抛投物理 + Win32 API 活动窗口顶边停靠 |
| [VPet / OpenPets](https://openpets.dev/alternatives) | 饱食度/心情/精力/好感养成、低占用透明无边框置顶窗、标准透明 PNG 精灵 | PyQt6 原生透明通道 + Per-Monitor DPI v2 高分屏适配 |
| [c-dom/deepseek-pet](https://github.com/c-dom/deepseek-pet) & [ds-pet](https://github.com/mhmdalsaisi/ds-pet) | DeepSeek 主题桌宠、AI 聊天与思考状态动画 | 深度融合鲸鱼娘人设（爱吃白米饭、拒绝被叫「大肥鱼」）、支持 `deepseek-chat` 与 `deepseek-reasoner` 流式输出 |

---

## ✨ 核心功能

- **🎨 专属 DeepSeek 鲸鱼娘 6 状态高清透明立绘**
  - `idle`（待机招手）、`happy`（捧热腾腾白米饭开心笑）、`thinking`（DeepSeek 思考推理摇尾）、`sleep`（抱鲸鱼抱枕打盹）、`drag`（被拎起卫衣领子惊慌踢腿）、`angry`（被叫「大肥鱼」傲娇炸毛）。
  - 内置 30fps 程序化微动画（呼吸缩放、轻柔漂浮、散步左右翻转、拖拽惯性倾斜、摸头爱心/白米饭粒子特效）。
- **🖱️ Windows 11 原生桌面交互与物理**
  - **单击摸头**：增加心情与好感，触发开心立绘、爱心粒子与傲娇台词气泡。
  - **双击聊天**：快速唤起 DeepSeek AI 悬浮对话窗。
  - **左键拖拽与抛投**：拎起拖到屏幕任意位置，松手受重力落回任务栏上方，或自动**停靠在当前 Windows 活动窗口标题栏顶边**。
  - **自主行为 & 勿扰控制**：定时自主散步、随机卖萌吐槽；支持锁定位置、调节大小与透明度、勿扰模式、**鼠标穿透**与**系统托盘**控制。
- **🍚 鲸鱼娘养成与彩蛋互动**
  - 饱食度、心情、精力、好感度/等级四维持久化存档（`%APPDATA%\DeepSeekWhalePet\config.json`）。
  - 专属投喂菜单：**热腾腾白米饭**（最爱！）、深海小鱼干、算力薄荷糖、深蓝气泡水。
  - 经典彩蛋：右键点击「喊她『大肥鱼』」触发傲娇炸毛动画！
- **🤖 DeepSeek AI 桌面助手（在线 + 离线双模式）**
  - 原生支持 DeepSeek API（`deepseek-chat` / `deepseek-reasoner` 含思维链展示）及任意 OpenAI 兼容接口（如本地 Ollama）。
  - **剪贴板一键问答**：复制代码或文本后，一键让鲸鱼娘解释代码、中英互译或润色文字，推理时自动切换 `thinking` 摇尾状态。
  - 无需 API Key 也可离线对话互动。
- **🍅 桌面效率工具箱 & Windows 11 特性**
  - **番茄钟专注计时**（25/5 分钟循环，到点气泡提醒并增加好感）。
  - **悬浮待办便签**（每完成 1 项待办奖励鲸鱼娘 1 碗白米饭）。
  - **喝水/护眼定时提醒** & **Windows CPU/内存实时监控**（高负载时鲸鱼娘弹出吐槽提醒）。
  - **Windows 11 高 DPI 清晰渲染** & **注册表一键开机自启**。

---

## 🚀 快速开始（Windows 11）

### 方式一：Python 源码运行（推荐开发者）

需要 **Python 3.10+**（Windows 11）：

```powershell
git clone https://github.com/Kotabo-Zhao/deepseek-whale-pet.git
cd deepseek-whale-pet
pip install -r requirements.txt
python main.py
```

### 方式二：本地一键打包为单文件 `.exe`

在 Windows 11 上直接双击运行仓库根目录的 `build_windows.bat`，或在终端执行：

```powershell
.\build_windows.bat
```

打包完成后，直接在 `dist\DeepSeekWhalePet.exe` 双击运行，无需 Python 环境。

### 方式三：GitHub Actions 自动构建产物

本仓库已配置 `.github/workflows/build-windows.yml`，每次推送代码到 `main` 分支都会在 `windows-latest` 上自动运行单元测试并构建 `DeepSeekWhalePet-Windows11-x64`（内含 `DeepSeekWhalePet.exe`），可在 GitHub 仓库的 **Actions** 页面直接下载运行。

---

## ⚙️ 配置 DeepSeek API

1. 启动后**右键点击鲸鱼娘** → **「设置与 DeepSeek API」**。
2. 填入你的 DeepSeek API Key（可从 [DeepSeek 开放平台](https://platform.deepseek.com/) 获取），模型可选 `deepseek-chat` 或 `deepseek-reasoner`，也支持填写本地 Ollama 的 OpenAI 兼容地址。
3. 点击**「保存并应用」**即可实时生效（配置仅保存在本地 `%APPDATA%\DeepSeekWhalePet\config.json`）。

---

## 📁 项目结构

```text
deepseek-whale-pet/
├── main.py                              # 应用入口（Windows 11 DPI 感知与启动）
├── requirements.txt                     # Python 依赖
├── deepseek_whale_pet.spec              # PyInstaller 单文件打包配置
├── build_windows.bat                    # Windows 11 一键打包脚本
├── .github/workflows/build-windows.yml  # GitHub Actions 自动测试与 .exe 构建
├── assets/
│   ├── sprites/                         # 6 状态 512x512 透明背景鲸鱼娘精灵图
│   ├── icon.ico / icon.png              # Windows 应用与系统托盘图标
│   └── preview_sprites.png              # 精灵图预览拼图
├── src/
│   ├── config.py                        # 配置与养成状态持久化管理
│   ├── win_utils.py                     # Windows 11 DPI、活动窗口检测、开机自启、系统监控
│   ├── pet_state.py                     # 养成数值、投喂菜单、傲娇台词与行为状态机
│   ├── ai_client.py                     # DeepSeek 流式对话与离线兜底引擎
│   └── ui/
│       ├── pet_window.py                # 透明置顶无边框主窗口、物理与粒子系统、托盘菜单
│       ├── speech_bubble.py             # 悬浮毛玻璃圆角对话气泡
│       ├── chat_dialog.py               # DeepSeek AI 聊天与剪贴板快捷助手
│       ├── tools_dialog.py              # 番茄钟、待办清单与系统状态监控面板
│       └── settings_dialog.py           # 外观、API 与开机自启设置面板
└── tests/
    └── test_core.py                     # 核心逻辑与素材完整性单元测试
```

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。DeepSeek 鲸鱼娘为二次元社区同人萌化形象，本项目与 DeepSeek 官方无从属关系。
