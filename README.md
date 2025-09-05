# RoboTwin Replication V1

一个基于大模型驱动的具身智能机械臂抓取仿真项目。

## 项目简介

这个项目实现了一个机械臂仿真环境，具备以下功能：

- **大模型交互**: 通过自然语言指令控制机械臂
- **3D仿真环境**: 基于Sapien的物理仿真
- **智能抓取**: 机械臂自动抓取目标物体
- **多种场景**: 支持多种物体和环境配置

## 主要特性

- 🤖 智能机械臂控制系统
- 🗣️ 自然语言指令处理
- 🎯 精确的物体抓取
- 🌐 3D可视化仿真环境
- 📊 实时状态监控

## 项目结构

```
├── main.py                          # 主程序入口
├── env.py                           # 仿真环境定义
├── RobotArmControl.py               # 机械臂控制器
├── ActionExecutor.py                # 动作执行器
├── llm.py                           # 大模型接口
├── assets/                          # 资源文件
│   ├── robot/                       # 机器人模型
│   ├── objects/                     # 物体模型
│   └── aligned/                     # 对齐的资源
├── 代码分解/                         # 模块化代码
│   ├── environment_initialization.py # 环境初始化模块
│   ├── simple_test.py              # 简单测试脚本
│   └── README_环境初始化.md         # 环境初始化文档
└── README.md                        # 项目说明
```

# 各模块介绍
### 环境模块(env.py)

```python
class RobotArmEnv:
    def __init__(self)              # 初始化和路径检查
    def create_scene(self)          # 步骤1: 创建物理场景
    def setup_lighting(self)        # 步骤2: 设置光照
    def create_viewer(self)         # 步骤3: 创建查看器
    def load_robot(self)            # 步骤4: 加载机械臂
    def create_table(self)          # 步骤5: 创建桌面
    def create_cubes(self)          # 步骤6: 创建物体
    def initialize_complete_environment(self)  # 完整初始化流程
    def run_simulation(self)        # 运行仿真循环
```

### 环境参数设置

### 物理参数

- **时间步长**: 1/240秒
- **重力**: 标准地球重力
- **材质属性**: 静摩擦=1, 动摩擦=1, 弹性=0

### 机械臂配置

- **模型**: Franka Emika Panda
- **关节数**: 9个关节 (7个主要关节 + 2个手指)
- **驱动属性**: 刚度=1000, 阻尼=200
- **初始姿态**: 预设的安全起始位置

### 场景布局

- **桌面**: 0.8m × 0.8m × 0.05m, 位置 [0.56, 0, -0.025]
- **红色方块**: 0.04×0.04×0.12m, 位置 [0.4, 0.3, 0.06]
- **绿色方块**: 0.04×0.04×0.08m, 位置 [0.2, -0.3, 0.04]
- **蓝色方块**: 0.04×0.04×0.14m, 位置 [0.6, 0.1, 0.07]

![环境初始化](md_img/环境初始化.png)


### 机械臂控制系统模块(RobotArmControl.py)

```python
class RobotArmControl:
    def __init__(self)                      # 初始化控制器和规划器
    def _setup_planner(self)                # 配置运动规划器
    def _follow_path(self)                  # 路径跟踪执行
    def open_gripper(self)                  # 夹爪开启控制
    def close_gripper(self)                 # 夹爪关闭控制
    def move_to_pose(self)                  # 位姿运动控制
    def move_to_position(self)              # 位置运动控制
    def move_above_position(self)           # 悬停运动控制
    def grasp_at_position(self)             # 抓取动作序列
    def place_at_position(self)             # 放置动作序列
```



### 动作执行器模块(ActionExecutor.py)

```python
class ActionExecutor:
    def __init__(self)                      # 初始化执行器和动作映射
    def add_actions(self)                   # 添加动作序列到队列
    def execute_all_actions(self)           # 批量执行队列中所有动作
    def _execute_action(self)               # 单个动作执行调度
    def _execute_open_gripper(self)         # 夹爪开启动作执行
    def _execute_close_gripper(self)        # 夹爪关闭动作执行
    def _execute_move_to_position(self)     # 位置移动动作执行
    def _execute_move_above_position(self)  # 悬停移动动作执行
    def _execute_grasp_at_position(self)    # 抓取动作执行
    def _execute_place_at_position(self)    # 放置动作执行
    def _generate_feedback(self)            # 生成执行反馈信息
```


### 大模型接口模块(llm.py)

```python
class LLMInterface:
    def __init__(self)                      # 初始化API客户端和对话历史
    def _get_system_prompt(self)            # 构建系统提示词
    def _extract_json_from_text(self)       # 从回复中提取JSON
    def parse_instruction(self)             # 解析自然语言指令
    def provide_feedback(self)              # 提供执行反馈
```

# 系统执行流程

![流程概览](md_img/流程概览图.png)


1. **用户指令输入** 📝
   - 用户通过自然语言描述机械臂任务
   - 支持复杂的抓取、移动、放置等指令

2. **语言理解与解析** 🧠
   - 自然语言指令传递给大模型进行解析

3. **动作序列生成** ⚙️
   - 大模型按照标准化格式返回结构化动作序列
   - 输出格式为JSON，包含任务规划和具体动作列表
   
   ```json
    {
        "plan": "任务执行计划的描述",
        "actions": [
            {"action": "动作名称", "params": {"参数名": 参数值}},
            ...
        ]
    }
   ```

4. **动作解析与分发** 🔄
   - 动作执行器解析JSON格式的动作序列
   - 提取动作名称、参数，并进行有效性验证

5. **机械臂控制执行** 🤖
   - 动作执行器调用机械臂控制器执行具体操作
   - 包括路径规划、运动控制、夹爪操作等

6. **环境状态更新** 🌐
   - 实时更新仿真环境中的物体状态
   - 检测碰撞、物理交互等事件

7. **执行反馈生成** 📊
   - 生成详细的执行结果反馈
   - 将状态信息传递给大模型用于下一轮决策

# 目前存在的问题

大模型对环境的理解不足，导致任务成功执行率低
