"""
大模型驱动下的具身智能机械臂抓取 - 仿真环境

这个文件实现了一个基于SAPIEN的仿真环境类，用于机械臂抓取任务。
环境设置与demo.py中的环境完全一致，包括物体摆放、机械臂初始化参数和摄像机参数等。

概念：
    - 场景(Scene)创建与配置
    - 机械臂(Robot)加载与控制
    - 物体(Actor)创建与摆放
    - 光照系统设置
    - 观察器(Viewer)设置
"""

import sapien as sapien
from sapien.utils import Viewer
import numpy as np
from RobotArmControl import RobotArmControl


class RobotArmEnv:
    """机械臂抓取仿真环境类"""
    
    def __init__(self):
        """初始化仿真环境"""
        # 创建物理场景
        self.scene = sapien.Scene()
        
        # 设置物理模拟时间步长为1/240秒，值越小模拟越精确
        self.scene.set_timestep(1 / 240.0)
        
        # 添加地面，高度为-0.8
        self.scene.add_ground(-0.8)
        
        # 创建物理材质(静摩擦系数, 动摩擦系数, 弹性系数)
        physical_material = self.scene.create_physical_material(1, 1, 0.0)
        self.scene.default_physical_material = physical_material
        
        # 设置场景光照，使场景更加真实
        self.scene.set_ambient_light([0.5, 0.5, 0.5])  # 设置环境光强度
        self.scene.add_directional_light([0, 1, -1], [0.5, 0.5, 0.5], shadow=True)  # 添加定向光源，支持阴影
        self.scene.add_point_light([1, 2, 2], [1, 1, 1], shadow=True)  # 添加点光源1
        self.scene.add_point_light([1, -2, 2], [1, 1, 1], shadow=True)  # 添加点光源2
        self.scene.add_point_light([-1, 0, 1], [1, 1, 1], shadow=True)  # 添加点光源3
        
        # 创建场景查看器
        self.viewer = self.scene.create_viewer()
        
        # 设置相机位置和角度
        self.viewer.set_camera_xyz(x=1.2, y=0.25, z=0.4)
        self.viewer.set_camera_rpy(r=0, p=-0.4, y=2.7)
        # 设置相机参数：近裁剪面、远裁剪面和视场角
        self.viewer.window.set_camera_parameters(near=0.05, far=100, fovy=1)
        
        # 加载Panda机器人模型
        self._load_robot()
        
        # 创建桌面和物体
        self._create_table()
        self._create_cubes()
        
        # 创建机械臂控制器
        self.robot_control = RobotArmControl(self.robot, self.scene, self.viewer)
    
    def _load_robot(self):
        """加载Panda机械臂到场景中"""
        # 创建URDF加载器
        loader = self.scene.create_urdf_loader()
        # 设置固定根链接
        loader.fix_root_link = True
        # 加载Panda机器人URDF模型
        self.robot = loader.load(r"assets/robot/panda/panda.urdf")
        # 设置机器人根部位姿
        self.robot.set_root_pose(sapien.Pose([0, 0, 0], [1, 0, 0, 0]))
        
        # 设置机器人初始关节位置
        init_qpos = [0, 0.19634954084936207, 0.0, -2.617993877991494, 0.0, 2.941592653589793, 0.7853981633974483, 0, 0]
        self.robot.set_qpos(init_qpos)
        
        # 获取机器人主动关节并设置驱动属性
        self.active_joints = self.robot.get_active_joints()
        for joint in self.active_joints:
            joint.set_drive_property(stiffness=1000, damping=200)  # 设置关节驱动属性(刚度和阻尼)
    
    def _create_table(self):
        """创建桌面"""
        builder = self.scene.create_actor_builder()
        builder.add_box_collision(half_size=[0.4, 0.4, 0.025])  # 添加碰撞箱体
        builder.add_box_visual(half_size=[0.4, 0.4, 0.025])  # 添加可视箱体
        self.table = builder.build_kinematic(name='table')  # 构建桌子为运动学物体(不受物理力影响)
        self.table.set_pose(sapien.Pose([0.56, 0, - 0.025]))  # 设置桌子位置
    
    def _create_cubes(self):
        """创建三个不同颜色的立方体"""
        # 创建红色方块
        builder = self.scene.create_actor_builder()
        builder.add_box_collision(half_size=[0.02, 0.02, 0.06])  # 添加碰撞箱体
        builder.add_box_visual(half_size=[0.02, 0.02, 0.06], material=[1, 0, 0])  # 添加红色可视箱体
        self.red_cube = builder.build(name='red_cube')  # 构建红色方块为动力学物体
        self.red_cube.set_pose(sapien.Pose([0.4, 0.3, 0.06]))  # 设置红色方块位置

        # 创建绿色方块
        builder = self.scene.create_actor_builder()
        builder.add_box_collision(half_size=[0.02, 0.02, 0.04])
        builder.add_box_visual(half_size=[0.02, 0.02, 0.04], material=[0, 1, 0])  # 添加绿色可视箱体
        self.green_cube = builder.build(name='green_cube')  # 构建绿色方块
        self.green_cube.set_pose(sapien.Pose([0.2, -0.3, 0.04]))  # 设置绿色方块位置

        # 创建蓝色方块
        builder = self.scene.create_actor_builder()
        builder.add_box_collision(half_size=[0.02, 0.02, 0.07])
        builder.add_box_visual(half_size=[0.02, 0.02, 0.07], material=[0, 0, 1])  # 添加蓝色可视箱体
        self.blue_cube = builder.build(name='blue_cube')  # 构建蓝色方块
        self.blue_cube.set_pose(sapien.Pose([0.6, 0.1, 0.07]))  # 设置蓝色方块位置
    
    def step(self):
        """推进仿真一步"""
        # 计算被动力（重力和科里奥利/离心力）并应用
        qf = self.robot.compute_passive_force(
            gravity=True,  # 计算重力
            coriolis_and_centrifugal=True,  # 计算科里奥利力和离心力
        )
        self.robot.set_qf(qf)  # 施加被动力以平衡机器人
        
        # 推进物理模拟一步
        self.scene.step()
        # 更新渲染器中的世界状态
        self.scene.update_render()
        # 渲染当前帧
        self.viewer.render()
    
    def run(self):
        """运行仿真循环"""
        while not self.viewer.closed:
            self.step()
    
    def get_robot_control(self):
        """获取机械臂控制器
        
        返回:
            RobotArmControl: 机械臂控制器实例
        """
        return self.robot_control


def main():
    """主函数，创建并运行仿真环境"""
    env = RobotArmEnv()
    env.run()


if __name__ == "__main__":
    main() 