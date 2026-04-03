# 币安永续合约 K线查看器

一个 Windows 桌面应用程序，通过币安交易所 API 获取所有永续合约交易对，并显示 K 线图。

## 功能

- 自动获取币安所有 USDT 永续合约交易对
- 支持搜索/筛选交易对
- 支持多种 K 线周期 (1分钟 ~ 1周)
- 可调整 K 线数量 (50 ~ 1500)
- 专业暗色主题 K 线图
- 成交量显示
- 支持图表缩放/拖动

## 安装

```bash
# 安装依赖
pip install -r requirements.txt
```

## 运行

```bash
python run.py
```

## 使用说明

1. 启动后自动加载所有永续合约交易对
2. 左侧列表选择交易对（支持搜索过滤）
3. 右上方选择 K 线周期和数量
4. 点击「刷新」按钮更新数据

## 依赖

- Python 3.8+
- requests - HTTP 请求
- pandas - 数据处理
- matplotlib - 图表基础
- mplfinance - 专业 K 线图渲染

## 打包为 EXE（可选）

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "币安K线查看器" run.py
```

打包后的 exe 文件在 `dist/` 目录中。
