# Q版蟑螂桌宠（Cockroach Pet）

一只用 Python + PyQt5 手绘出来的 Q 版卡通小蟑螂，住在你的 Windows 桌面上：自己到处溜达、被戳一下就加速逃跑、会跟你说话，还能换皮肤、调大小、跟着鼠标跑。

![桌宠预览](preview.png)

> 这是一个用 AI 编程工具 Trae 写出来的练手/娱乐小项目，源码已公开，欢迎学习交流。

## 功能一览

- 透明无边框窗口，没有任务栏占位，只有一只 Q 版小蟑螂在桌面上爬
- 自主随机爬行，碰到屏幕边缘自动反弹
- 左键点它：受惊加速逃跑 3～5 秒（还带速度线）
- 按住拖动：可以把它拎到屏幕上的任意位置
- 右键菜单、系统托盘菜单双入口
- 3 种模式：自由爬行 / 跟随鼠标 / 休息睡觉
- 5 种皮肤颜色：棕色、蓝色、绿色、粉色、金色
- 4 种体型：小 / 中 / 大 / 巨大
- 心情系统：会开心、会低落，影响台词和眼睛颜色
- 随机对话气泡：「好开心!」「爬呀爬~」「陪我玩嘛~」……
- 可一键开启 Windows 开机自动启动

## 直接下载使用（推荐，不用装 Python）

1. 打开本仓库的 [Releases](../../releases/latest) 页面，下载 `CockroachPet.exe`
2. 双击运行即可。程序没有主窗口，屏幕上会直接出现一只小蟑螂，同时任务栏右下角会出现一个蟑螂小图标
3. 退出：**右键点蟑螂 → 退出蟑螂**，或 **右键托盘图标 → 退出**

**系统要求**：Windows 10 / 11（64 位）。首次启动可能要等几秒（单文件打包需要先解压），属正常现象。

> 如果 Windows 弹出「Microsoft Defender SmartScreen 已阻止此应用」，点「更多信息」→「仍要运行」即可。这个 exe 是用 PyInstaller 自己打包的，没有花钱买数字签名，不是病毒。

## 怎么玩（操作说明）

| 操作 | 效果 |
| --- | --- |
| **左键单击**蟑螂 | 吓它一跳，加速逃跑 3～5 秒，心情 +8 |
| **按住左键拖动** | 把它拎到屏幕任意位置；松手后心情 +3 |
| **右键单击**蟑螂 | 弹出菜单：切换模式、换皮肤、退出 |
| **右键托盘小蟑螂图标** | 切换模式、皮肤颜色、体型大小、查看心情、开机自动启动、退出 |
| **单击正在睡觉的蟑螂** | 把它叫醒，回到自由爬行模式，心情 +15 |

### 三种模式

- **自由爬行**（默认）：在屏幕上随机散步，偶尔改变方向，碰到边缘会拐弯
- **跟随鼠标**：追着你的鼠标光标跑；跑到鼠标旁边停下，心情会慢慢回升
- **休息睡觉**：原地蜷缩起来、闭眼打呼，身体一起一伏，还会冒出 Zzz

### 心情说明

心情值范围 0～100，会随时间长一点一点往下掉。被点、被拖、被摸、跟着你跑都会涨心情；心情影响它随机说的话和瞳孔颜色（低落时眼睛发灰，被吓到发红）。托盘菜单里能看到当前心情值。

## 从源码运行

需要本机装有 Python（建议 3.9 及以上）和 Windows 系统：

```bash
git clone https://github.com/dongk668/cockroach-pet.git
cd cockroach-pet
pip install -r requirements.txt
python cockroach_pet.py
```

> 整个程序只有 `cockroach_pet.py` 一个文件，蟑螂的身体、腿、触角、眼睛全部是用 QPainter 代码画出来的，不依赖任何图片素材。

## 自己打包成 exe

```bash
pip install pyinstaller
pyinstaller -F -w -n CockroachPet cockroach_pet.py
```

打包完成后在 `dist/CockroachPet.exe` 生成单文件可执行程序。

## 项目结构

```
cockroach-pet/
├── cockroach_pet.py   # 全部源码：窗口、绘制、动画、交互、托盘菜单
├── requirements.txt   # 依赖：PyQt5
├── preview.png        # 效果预览图
├── .gitignore
└── README.md
```

## 实现要点（给想改代码的朋友）

- 窗口：`Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool` + 半透明背景，实现「只有角色、没有窗口」
- 绘制：`paintEvent` 里用 `QPainter` 画椭圆身体、线条腿、贝塞尔曲线触角，`QTimer` 每 25ms 刷新一帧
- 朝向：身体跟着移动方向旋转，加速时加抖动和速度线
- 托盘：`QSystemTrayIcon` + `QMenu`，Windows 下托盘图标也由代码实时绘制
- 开机自启：写入注册表 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`，键名 `CockroachPet`
- 打包：PyInstaller 单文件模式（`-F -w`）

## 已知限制

- 仅支持 Windows（用到了 `winreg` 和 Windows 托盘行为）
- 只在主显示器范围内活动（按主屏分辨率做边界检测）
- exe 未做数字签名，首次运行可能被 SmartScreen 提示
- 没有自动更新，想要新功能得自己改源码重新打包

## 声明

本项目仅供学习与娱乐使用，未附加开源许可证；如需转载或二次开发，请先联系作者。
