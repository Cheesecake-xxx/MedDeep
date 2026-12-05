import os
import pytest

pytestmark = [pytest.mark.integration, pytest.mark.skipif(os.environ.get("MEDDEEP_INTEGRATION") != "1",
                  reason="设置 MEDDEEP_INTEGRATION=1 后使用已下载的真实数据和模型")]


def test_real_streamlit_all_three_modes_offline(monkeypatch):
    # 本地推理不应尝试联网；禁止 Requests 发请求以验证这一性质。
    import requests
    def deny_network(*args, **kwargs):
        raise AssertionError("离线界面检索试图访问网络")
    monkeypatch.setattr(requests.sessions.Session, "request", deny_network)
    from streamlit.testing.v1 import AppTest
    from meddeep.config import ROOT
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180).run()
    assert not app.exception
    assert app.title[0].value == "MedDeep"
    submit = next(button for button in app.button if button.label == "开始检索")
    submit.click().run()
    assert not app.exception and not app.error
    assert app.session_state["result"]["mode"] == "text_to_image"
    assert len(app.session_state["result"]["results"]) == 5
    for label, mode in [("以图搜文", "image_to_text"), ("以图搜图", "image_to_image")]:
        app.radio(key="mode").set_value(label).run()
        next(button for button in app.button if button.label == "开始检索").click().run()
        assert not app.exception and not app.error
        result = app.session_state["result"]
        assert result["mode"] == mode
        if mode == "image_to_image":
            assert result["query_image_id"] not in [row["id"] for row in result["results"]]
    app.radio(key="mode").set_value("以文搜图").run()
    app.text_input(key="query").set_value("头部 CT").run()
    next(button for button in app.button if button.label == "开始检索").click().run()
    assert not app.exception
    assert "中文自由文本尚未验证" in app.error[0].value


def test_real_trained_model_switch_comparison_and_joint_query_offline(monkeypatch):
    from meddeep.config import ROOT
    registry=ROOT / "outputs/phase2/model_registry.json"
    if not registry.exists():
        pytest.skip("正式模型尚未训练并通过 Validation 注册")
    import requests
    def deny_network(*args,**kwargs):
        raise AssertionError("训练模型推理不应联网")
    monkeypatch.setattr(requests.sessions.Session,"request",deny_network)
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(ROOT / "app.py"),default_timeout=180).run()
    assert not app.exception
    app.selectbox(key="model_choice").set_value("MedDeep Trained Model").run()
    app.checkbox[0].set_value(True).run()
    app.radio(key="mode").set_value("图文联合检索").run()
    next(b for b in app.button if b.label=="开始检索").click().run()
    assert not app.exception and not app.error
    result=app.session_state["result"]
    comparison=app.session_state["comparison"]
    assert result["model"]=="MedDeep Trained Model" and result["mode"]=="image_text_to_image"
    assert comparison["model"]=="Original BiomedCLIP"
    assert result["query_text"]==comparison["query_text"]
    assert result["query_image_id"] not in [r["id"] for r in result["results"]]
    app.selectbox(key="model_choice").set_value("Original BiomedCLIP").run()
    next(b for b in app.button if b.label=="开始检索").click().run()
    assert not app.exception and app.session_state["result"]["model"]=="Original BiomedCLIP"
