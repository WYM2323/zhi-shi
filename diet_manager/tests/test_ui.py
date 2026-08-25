import gradio as gr

from diet_manager.ui import build_app


def test_build_app_is_blocks():
    app = build_app(db_path=":memory:", device="cpu")
    assert isinstance(app, gr.Blocks)
