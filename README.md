# DayPilot Perception Core

🔮 **多模态感知与数据处理中心**

## 概述
DayPilot Perception Core 负责多模态传感器数据的实时采集、预处理和特征提取，为整个节律分析系统提供高质量的数据基础。

## 核心功能
- **多模态传感器集成**: IMU、HRV、皮肤温度、光照强度、睡眠信号
- **实时数据流处理**: 低延迟数据采集和流式处理
- **智能特征提取**: 从原始传感器数据中提取有意义的生理和行为特征
- **数据质量保证**: 自动数据验证、异常检测和缺失值处理

## 系统架构

### 传感器层 (sensors/)
#### IMU Handler
- 加速度计和陀螺仪数据采集
- 运动模式识别（久坐/行走/剧烈运动）
- 昼夜活动节律检测

#### Biometric Processor  
- 心率变异性(HRV)实时分析
- 皮肤温度和电导率(EDA)处理
- 自主神经系统状态评估

#### Environment Monitor
- 光照强度测量和昼夜节律同步
- 环境温湿度监测
- 睡眠质量信号采集

### 数据管道 (pipeline/)
#### Stream Processor
```
实时数据流处理引擎
- 多源数据时间戳同步
- 数据采样率标准化  
- 缓冲区管理和流控制
```

#### Feature Extractor
```
智能特征工程
- 时域和频域特征提取
- 生理信号模式识别
- 行为节律特征计算
```

#### Sync Engine
```
数据同步协调器
- 多传感器时间对齐
- 数据完整性验证
- 缺失数据插值处理
```

### 存储层 (storage/)
#### InfluxDB Client
- 时序数据高效存储
- 自动数据分区和压缩
- 历史数据查询优化

#### Redis Cache
- 实时数据缓存
- 特征向量临时存储
- 系统状态管理

## Agent Prompts

### SensorFusion Agent
```
Prompt: "You are a multi-modal sensor data fusion specialist. Your role is to:
- Continuously collect IMU, HRV, skin temperature, light intensity, and sleep signals
- Synchronize timestamps across different sensor streams  
- Validate data quality and handle missing values
- Output: Clean, aligned feature vectors every 15-minute intervals
Context: You're processing real-time biometric data for energy rhythm analysis."
```

### FeatureExtraction Agent
```
Prompt: "You are a biomedical signal processing expert. Your task is to:
- Extract meaningful features from raw sensor data (activity patterns, HRV metrics, circadian markers)
- Calculate rhythm stability indices and recovery indicators
- Detect anomalies and outliers in biological signals
- Output: Structured feature vectors ready for rhythm modeling
Focus: Transform raw data into interpretable energy state indicators."
```

### DataPipeline Agent
```
Prompt: "You are a real-time data orchestration manager. Your responsibilities:
- Manage data flow between sensors and downstream systems
- Ensure low-latency processing and data streaming
- Handle buffering, caching, and data persistence
- Monitor system health and sensor connectivity
- Output: Reliable data streams to rhythm intelligence system
Priority: Maintain 99.9% data availability for continuous monitoring."
```

## 技术栈
- **Backend**: Python 3.9+, FastAPI, asyncio
- **数据处理**: NumPy, SciPy, pandas
- **时序数据库**: InfluxDB 2.0
- **缓存**: Redis 6.0+
- **消息队列**: Apache Kafka
- **监控**: Prometheus + Grafana

## 数据输出格式
```json
{
  "timestamp": "2024-01-15T14:30:00Z",
  "user_id": "user_123",
  "features": {
    "activity_level": 0.65,
    "hrv_rmssd": 45.2,
    "skin_temp": 32.1,
    "light_intensity": 850,
    "sleep_efficiency": 0.87,
    "circadian_phase": 14.5
  },
  "quality_score": 0.94
}
```

## 快速开始

### 1. 安装依赖
```bash
# 克隆仓库
git clone https://github.com/yourusername/daypilot-perception-core.git
cd daypilot-perception-core

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境
```bash
# 复制环境配置文件
cp .env.example .env

# 编辑 .env 文件配置数据库连接等参数
```

### 3. 运行示例
```bash
# 运行示例程序（展示所有功能）
python example_usage.py

# 或启动完整的传感器采集系统
python -m sensors.start_collection
```

### 4. 查看日志
```bash
# 所有运行日志存储在 trace/ 目录
ls trace/

# 查看特定模块的日志
tail -f trace/imu_handler_$(date +%Y%m%d).log
tail -f trace/stream_processor_$(date +%Y%m%d).log
```

## 🔍 Trace Logging 调试系统

**重要**: 本系统不使用任何控制台日志，所有日志都存储在文件中用于调试。

### 特点
- ✅ **文件存储**: 所有日志存储在 `trace/` 目录
- ✅ **模块分离**: 每个模块有独立的日志文件
- ✅ **详细信息**: 包含时间戳、级别、函数、行号、上下文数据
- ✅ **特殊日志**: DATA_LOG（数据流）、PERF_LOG（性能）、STATE_CHANGE（状态变化）
- ✅ **调试友好**: 便于定位问题根因和追踪数据流

### 日志文件结构
```
trace/
├── imu_handler_20240115.log          # IMU传感器日志
├── biometric_processor_20240115.log  # 生物识别处理日志
├── environment_monitor_20240115.log  # 环境监测日志
├── stream_processor_20240115.log     # 流处理日志
├── feature_extractor_20240115.log    # 特征提取日志
├── sync_engine_20240115.log          # 同步引擎日志
├── influxdb_client_20240115.log      # InfluxDB日志
└── redis_cache_20240115.log          # Redis缓存日志
```

### 使用 TraceLogger
```python
from utils.trace_logger import get_trace_logger

logger = get_trace_logger("my_module")

# 基础日志
logger.info("操作开始")
logger.debug("处理数据", data_size=100)
logger.error("操作失败", error=exception)

# 数据日志（记录数据流）
logger.log_data("sensor_read", {"value": 123, "quality": 0.95})

# 性能日志（记录性能指标）
logger.log_performance("calculation", duration_ms=15.5, items=1000)

# 状态变化日志（追踪状态机）
logger.log_state_change("sensor", "idle", "collecting", reason="user_request")
```

详细文档请查看 [trace/README.md](trace/README.md)

## 🏗️ 实现状态

### ✅ 已完成
- [x] Trace logging 系统
- [x] IMU Handler（运动模式识别）
- [x] Biometric Processor（HRV分析、温度监测）
- [x] Environment Monitor（光照、睡眠环境）
- [x] Stream Processor（实时数据流处理）
- [x] Feature Extractor（时域/频域特征提取）
- [x] Sync Engine（多传感器时间同步）
- [x] InfluxDB Client（时序数据存储）
- [x] Redis Cache（实时数据缓存）
- [x] 配置系统和入口点

### 📋 核心特性
- **传感器采集**: 50Hz IMU、1Hz 生物指标、0.1Hz 环境监测
- **实时处理**: 15分钟间隔特征输出
- **数据同步**: 1秒时间窗口多传感器对齐
- **质量保证**: 自动异常检测和数据验证
- **性能监控**: 详细的性能指标记录

## 📊 数据流

```
传感器 → 数据采集 → 流处理 → 特征提取 → 存储
  ↓         ↓         ↓          ↓         ↓
IMU     缓冲管理    时间同步   时域特征   InfluxDB
生物     采样标准化   质量检查   频域特征   Redis
环境     异常检测    数据融合   节律分析   日志文件
```

## 🧪 示例代码

查看 `example_usage.py` 获取完整示例：
- 单独使用传感器
- 使用完整处理管道
- 特征提取
- 数据同步
- 存储系统

## 贡献指南
欢迎贡献代码！请确保：
1. 遵循 PEP 8 编码规范
2. 使用 TraceLogger 而不是 print/console.log
3. 添加适当的单元测试
4. 更新相关文档
5. 提交前运行完整测试套件

## 调试指南

当遇到问题时：
1. 确定相关模块（根据问题描述）
2. 查看对应的日志文件 `trace/{module}_*.log`
3. 搜索 ERROR 或 CRITICAL 级别的日志
4. 检查 DATA_LOG 查看数据流
5. 查看 STATE_CHANGE 了解状态转换
6. 分析 PERF_LOG 识别性能瓶颈

## 许可证
MIT License