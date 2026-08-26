"""临时辅助：组装「饮食健康管理系统」分发包（代码 + 前端 + 模型权重 + 启动器）。"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "饮食健康管理系统")


def cp(src, dst):
    src = os.path.join(ROOT, src)
    os.makedirs(os.path.dirname(os.path.join(DST, dst)), exist_ok=True)
    shutil.copy2(src, os.path.join(DST, dst))
    print("copy", dst)


def tree(src, dst):
    src = os.path.join(ROOT, src)
    shutil.copytree(
        src, os.path.join(DST, dst),
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pth"),
        dirs_exist_ok=True,
    )
    print("tree", dst)


def main():
    # 后端 + 前端
    for f in ("server.py", "launcher.py", "requirements.txt"):
        cp(os.path.join("webapp", f), os.path.join("webapp", f))
    tree("webapp/static", "webapp/static")

    # 逻辑包（不含测试）
    for f in ("__init__.py", "db.py", "food_db.py", "analysis.py",
              "advice.py", "estimator.py", "goals.py"):
        cp(os.path.join("diet_manager", f), os.path.join("diet_manager", f))

    # demo（估算入口依赖）
    cp("demo/app.py", "demo/app.py")

    # 模型代码（最小集合；不拷 pth 主干、utils、训练脚本）
    for f in ("__init__.py", "myswinb.py", "convnext1.py",
              "dual_swin_convnext.py", "three_D.py"):
        cp(os.path.join("vendor/OmniFood8K-food/model", f),
           os.path.join("vendor/OmniFood8K-food/model", f))
    for f in ("__init__.py", "adapter.py", "AFPN.py", "fusion.py"):
        cp(os.path.join("vendor/OmniFood8K-food/modules", f),
           os.path.join("vendor/OmniFood8K-food/modules", f))

    tree("vendor/Depth-Anything-V2/depth_anything_v2",
         "vendor/Depth-Anything-V2/depth_anything_v2")

    # 模型权重（4.6GB，必须随包）
    cp("vendor/weights/omnifood8k/ckpt_best.pth",
       "vendor/weights/omnifood8k/ckpt_best.pth")
    cp("vendor/weights/depth_anything/depth_anything_v2_vitl.pth",
       "vendor/weights/depth_anything/depth_anything_v2_vitl.pth")

    print("weights copied")


if __name__ == "__main__":
    main()
