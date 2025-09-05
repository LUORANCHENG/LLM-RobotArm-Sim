"""
大模型驱动下的具身智能机械臂抓取 - 机械臂控制类

这个文件实现了一个机械臂控制类，提供了一系列基本动作，用于机械臂抓取任务。
基本动作包括：移动到指定位姿、移动到指定位置上方、抓取和放置物体等。

概念：
    - 机械臂(Robot)控制
    - 路径规划
    - 抓取和放置操作
"""

import sapien as sapien
import mplib
import numpy as np
from mplib import Pose


class RobotArmControl:
    """机械臂控制类，提供基本动作"""
    
    def __init__(self, robot, scene, viewer):
        """初始化控制类
        
        参数:
            robot: 机械臂实例
            scene: 场景实例
        """
        self.robot = robot
        self.scene = scene
        self.viewer = viewer
        self.active_joints = self.robot.get_active_joints()
        
        # 设置规划器
        self._setup_planner()
    
    def _setup_planner(self):
        """设置运动规划器，配置机器人模型和规划参数"""
        # 获取机器人链接和关节名称
        link_names = [link.get_name() for link in self.robot.get_links()]
        joint_names = [joint.get_name() for joint in self.robot.get_active_joints()]
        
        # 创建运动规划器实例
        self.planner = mplib.Planner(
            urdf=r"assets/robot/panda/panda.urdf",
            srdf=r"assets/robot/panda/panda.srdf",
            user_link_names=link_names,
            user_joint_names=joint_names,
            move_group="panda_hand",
            joint_vel_limits=np.ones(7),
            joint_acc_limits=np.ones(7))
    
    def _follow_path(self, result):
        """让机器人按照规划路径运动
        
        参数:
            result: 规划结果，包含位置和速度轨迹
        """
        n_step = result['position'].shape[0]
        for i in range(n_step):
            # 计算被动力（重力和科里奥利/离心力）
            qf = self.robot.compute_passive_force(
                gravity=True,
                coriolis_and_centrifugal=True)
            self.robot.set_qf(qf)
            
            # 设置前7个关节(机械臂关节)的目标位置和速度
            for j in range(7):
                self.active_joints[j].set_drive_target(result['position'][i][j])
                self.active_joints[j].set_drive_velocity_target(result['velocity'][i][j])
            
            self.scene.step()
            if i % 4 == 0:  # 每4步更新一次渲染
                self.scene.update_render()
                self.viewer.render()
    
    def open_gripper(self):
        """打开夹爪"""
        # 设置最后两个关节(夹爪关节)的目标位置为0.4
        for joint in self.active_joints[-2:]:
            joint.set_drive_target(0.4)
        
        # 运行100步物理模拟，等待夹爪完全打开
        for i in range(100): 
            qf = self.robot.compute_passive_force(
                gravity=True, 
                coriolis_and_centrifugal=True)
            self.robot.set_qf(qf)
            
            self.scene.step()
            if i % 4 == 0:
                self.scene.update_render()
                self.viewer.render()
    
    def close_gripper(self):
        """关闭夹爪"""
        # 设置最后两个关节(夹爪关节)的目标位置为0
        for joint in self.active_joints[-2:]:
            joint.set_drive_target(0)
        
        # 运行100步物理模拟，等待夹爪完全关闭
        for i in range(100):
            qf = self.robot.compute_passive_force(
                gravity=True, 
                coriolis_and_centrifugal=True)
            self.robot.set_qf(qf)
            
            self.scene.step()
            if i % 4 == 0:
                self.scene.update_render()
                self.viewer.render()
    
    def move_to_pose(self, pose, use_screw=True):
        """移动机械臂到指定位姿
        
        参数:
            pose: 目标位姿 [x, y, z, qx, qy, qz, qw] 或 mplib.Pose 对象
            use_screw: 是否使用螺旋线插值算法，默认为True
            
        返回:
            0: 成功, -1: 失败
        """
        # 如果输入是列表或数组，转换为Pose对象
        if isinstance(pose, (list, np.ndarray)) and len(pose) == 7:
            pose = Pose(pose[:3], pose[3:])
        
        if use_screw:
            # 首先尝试使用螺旋线插值算法
            print("尝试使用螺旋线插值算法")
            result = self.planner.plan_screw(pose, self.robot.get_qpos(), time_step=1/250)
            if result['status'] != "Success":
                # 回退到RRTConnect算法
                print("尝试使用RRTConnect算法")
                result = self.planner.plan_pose(pose, self.robot.get_qpos(), time_step=1/250)
                if result['status'] != "Success":
                    print(f"规划失败: {result['status']}")
                    return -1
        else:
            # 使用RRTConnect算法规划
            print("尝试使用RRTConnect算法")
            result = self.planner.plan_pose(pose, self.robot.get_qpos(), time_step=1/250)
            if result['status'] != "Success":
                print(f"规划失败: {result['status']}")
                return -1
        
        self._follow_path(result)
        return 0
    
    def move_to_position(self, position, orientation=None):
        """移动到指定位置，可选指定方向
        
        参数:
            position: 目标位置 [x, y, z]
            orientation: 目标方向四元数 [qx, qy, qz, qw]，默认为向下方向 [0, 1, 0, 0]
            
        返回:
            0: 成功, -1: 失败
        """
        # 如果未指定方向，默认使用向下方向（夹爪朝下）
        if orientation is None:
            orientation = [0, 1, 0, 0]  # 绕x轴旋转180度的四元数
        
        # 创建目标位姿
        pose = Pose(position, orientation)
        
        # 调用move_to_pose移动到目标位置
        return self.move_to_pose(pose)
    
    def move_above_position(self, position, height=0.2, orientation=None):
        """移动到指定位置上方
        
        参数:
            position: 目标位置 [x, y, z]
            height: 在z轴方向上增加的高度，默认为0.2
            orientation: 目标方向四元数 [qx, qy, qz, qw]，默认为向下方向 [0, 1, 0, 0]
            
        返回:
            0: 成功, -1: 失败
        """
        # 创建上方位置
        above_position = position.copy()
        above_position[2] += height
        
        # 调用move_to_position移动到上方位置
        return self.move_to_position(above_position, orientation)
    
    def grasp_at_position(self, position, orientation=None):
        """在指定位置执行抓取动作
        
        参数:
            position: 抓取位置 [x, y, z]
            orientation: 抓取方向四元数 [qx, qy, qz, qw]，默认为向下方向 [0, 1, 0, 0]
            
        返回:
            0: 成功, -1: 失败
        """
        # 1. 移动到物体上方
        if self.move_above_position(position, height=0.2, orientation=orientation) != 0:
            return -1
        
        # 2. 打开夹爪
        self.open_gripper()
        
        # 3. 下降到抓取位置
        if self.move_to_position(position, orientation) != 0:
            return -1
        
        # 4. 关闭夹爪抓取物体
        self.close_gripper()
        
        # 5. 提起物体
        above_position = position.copy()
        above_position[2] += 0.2
        if self.move_to_position(above_position, orientation) != 0:
            return -1
        
        return 0
    
    def place_at_position(self, position, orientation=None):
        """在指定位置放置物体
        
        参数:
            position: 放置位置 [x, y, z]
            orientation: 放置方向四元数 [qx, qy, qz, qw]，默认为向下方向 [0, 1, 0, 0]
            
        返回:
            0: 成功, -1: 失败
        """
        # 1. 移动到放置位置上方
        if self.move_above_position(position, height=0.2, orientation=orientation) != 0:
            return -1
        
        # 2. 下降到放置位置
        if self.move_to_position(position, orientation) != 0:
            return -1
        
        # 3. 打开夹爪释放物体
        self.open_gripper()
        
        # 4. 提起机械臂
        above_position = position.copy()
        above_position[2] += 0.2
        if self.move_to_position(above_position, orientation) != 0:
            return -1
        
        return 0