"""MedDeep Phase 1：所有结果来自本地真实 BiomedCLIP 特征库。"""
import json
import logging
import streamlit as st
from meddeep.config import configure_runtime, load_config,ROOT
configure_runtime()
from meddeep.retrieval.service import RetrievalService
from meddeep.storage import digest,file_sha256

st.set_page_config(page_title="MedDeep · 医学多模态检索", page_icon="🔬", layout="wide")
cfg = load_config()


@st.cache_resource(show_spinner="正在校验并载入真实图文索引…")
def get_service(bundle_version: tuple, checkpoint: str | None = None) -> RetrievalService:
    return RetrievalService(load_config(),checkpoint)


def use_example(query: str):
    st.session_state["query"] = query


st.title("MedDeep")
st.markdown("**医学多模态智能检索** · 冻结 BiomedCLIP / ROCOv2 / 精确余弦检索")
st.caption("本地教学与研究原型。相似度用于语义检索，不是疾病诊断置信度；不用于临床诊断。")
bundle = cfg["paths"]["features"] / cfg["dataset"]["split"] / "features.npz"
manifest = cfg["paths"]["data"] / cfg["dataset"]["split"] / "manifest.jsonl"
try:
    model_provenance = cfg["paths"]["model"] / "provenance.json"
    service = get_service(tuple(path.stat().st_mtime_ns for path in [bundle, manifest, model_provenance]))
except (FileNotFoundError, ValueError, OSError) as error:
    st.warning(str(error))
    st.code("python -m scripts.prepare_data\npython -m scripts.download_model\npython -m scripts.build_index")
    st.stop()

search_tab, data_tab, experiment_tab = st.tabs(["智能搜索", "检索库与来源", "运行验证"])
registry_path = ROOT / "outputs/phase2/model_registry.json"
registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else None
original_service = service
trained_service = None
if registry:
    checkpoint = ROOT / registry["checkpoint"]
    if file_sha256(checkpoint) != registry["sha256"]:
        st.error("训练模型 checkpoint 校验失败，请检查模型注册记录。")
        st.stop()
    trained_service = get_service((bundle.stat().st_mtime_ns,registry["sha256"]),str(checkpoint))

with search_tab:
    model_choice = st.selectbox("检索模型",["Original BiomedCLIP"]+(["MedDeep Trained Model"] if trained_service else []),key="model_choice")
    compare = st.checkbox("同一查询对比原始模型与训练后模型",disabled=trained_service is None)
    service = trained_service if model_choice=="MedDeep Trained Model" else original_service
    st.caption("当前交互候选库仍为 32 对演示图文；正式 Validation/Test 指标来自独立完整候选库，见运行验证。")
    mode = st.radio("检索模式", ["以文搜图", "以图搜文", "以图搜图","图文联合检索"], horizontal=True, key="mode")
    if mode in {"以文搜图","图文联合检索"}:
        st.caption("输入英文医学描述。点击中英对照示例会填入固定英文，中文自由文本检索尚未验证。")
        examples = [("头部 CT · Head CT", "Head CT demonstrating left parotiditis."),
                    ("胸部 CT · Chest CT", "Computed tomography of the chest showing a breast nodule."),
                    ("脑部 MRI · Brain MRI", "Magnetic resonance imaging of the brain."),
                    ("腹部超声 · Ultrasound", "Abdominopelvic ultrasound scan showing ectopic kidneys.")]
        for column, (label, query) in zip(st.columns(4), examples, strict=True):
            column.button(label, on_click=use_example, args=(query,), use_container_width=True)
    with st.form("search"):
        if "query" not in st.session_state:
            st.session_state["query"] = "Head CT demonstrating left parotiditis."
        text = st.text_input("英文医学查询", key="query", disabled=mode not in {"以文搜图","图文联合检索"})
        selected_id = st.selectbox("内置医学图像", [row["id"] for row in service.records],
                                   disabled=mode == "以文搜图", key="selected_id")
        k = st.slider("Top-K 证据预算", 1, min(20, len(service.records)),
                      min(cfg["retrieval"]["top_k"], len(service.records)))
        text_weight = st.slider("图文融合：文字权重",0.0,1.0,0.5,0.05,disabled=mode!="图文联合检索")
        if mode=="图文联合检索":
            st.caption("归一化向量加权融合，仅控制相似度方向，不表示复杂逻辑条件推理；图像权重大于零时排除查询图片。")
        st.caption(f"当前模型：{model_choice}"+(f" · 按 Validation 选取 {registry['selected_variant']}" if registry and model_choice!="Original BiomedCLIP" else ""))
        submitted = st.form_submit_button("开始检索", type="primary")
    if mode != "以文搜图":
        chosen = service.records[service.id_to_position[selected_id]]
        with st.expander("查看当前查询图像", expanded=True):
            st.image(str(cfg["paths"]["data"] / chosen["image_path"]), width=300)
            st.write(chosen["caption"])
    if submitted:
        try:
            mapping = {"以文搜图": "text_to_image", "以图搜文": "image_to_text", "以图搜图": "image_to_image","图文联合检索":"image_text_to_image"}
            with st.spinner("正在使用真实特征检索…首次文字查询需要载入模型。"):
                st.session_state["result"] = service.search(mapping[mode], text, selected_id, k,text_weight)
                if compare:
                    other = original_service if service is trained_service else trained_service
                    other.encoder = service.encoder
                    st.session_state["comparison"] = other.search(mapping[mode],text,selected_id,k,text_weight)
                else:
                    st.session_state.pop("comparison",None)
        except (ValueError, RuntimeError, OSError) as error:
            st.session_state.pop("result", None)
            st.session_state.pop("comparison",None)
            st.error(str(error))
            logging.exception("检索失败")
    if "result" in st.session_state:
        result = st.session_state["result"]
        st.divider()
        st.subheader("检索结果")
        query_description = result["query_text"] if result["mode"] == "text_to_image" else result["query_image_id"]
        if result["mode"]=="image_text_to_image":
            query_description=f"{result['query_image_id']} + {result['query_text']}（文字权重 {result['text_weight']:.2f}）"
        st.write(f"查询：{query_description}")
        st.caption(f"{result['model']} · {result['mode']} · {len(result['results'])} 条 · {result['seconds']:.3f} 秒 · "
                   f"{result['backend']} 精确检索 · 首次文本耗时包含模型加载")
        for row in result["results"]:
            image_column, text_column = st.columns([1, 3])
            image_column.image(str(cfg["paths"]["data"] / row["image_path"]), width=240)
            with text_column:
                st.markdown(f"**#{row['rank']} · {row['id']}**")
                st.write(row["caption"])
                st.caption("医学概念 CUI：" + (" · ".join(row["concepts"]) or "未提供"))
                st.write(f"余弦相似度：{row['score']:.4f}")
                with st.expander("来源与详情"):
                    st.write(f"官方划分：{row['split']} · 镜像许可：{row['dataset_license']}")
                    st.link_button("打开真实数据集来源", row["dataset_url"])
                    if row["paper_url"]:
                        st.link_button("查看原文", row["paper_url"])
                    else:
                        st.caption("当前数据字段未提供逐图论文链接与原文许可，暂不能追溯到论文。")
                    st.json({"image_sha256": row["image_sha256"], "dataset_revision": row["dataset_revision"]})
        if "comparison" in st.session_state:
            other=st.session_state["comparison"]
            st.subheader("同一查询 · 同一候选库模型对比")
            st.dataframe([{"名次":i+1,result["model"]:a["id"],result["model"]+" 图注":a["caption"],
                           other["model"]:b["id"],other["model"]+" 图注":b["caption"]}
                          for i,(a,b) in enumerate(zip(result["results"],other["results"]))],hide_index=True)

with data_tab:
    st.subheader(f"真实图文检索库 · {len(service.records)} 对")
    st.write("当前从官方 train 划分顺序抽取少量样本，仅用于工程闭环演示。没有将测试集用于训练或调参。")
    st.dataframe([{"数据 ID": row["id"], "英文图注": row["caption"], "医学概念": ", ".join(row["concepts"]),
                   "官方划分": row["split"]} for row in service.records], hide_index=True, use_container_width=True)
    st.markdown("[Hugging Face 镜像](https://huggingface.co/datasets/eltorio/ROCOv2-radiology) · "
                "[Zenodo 原始发布](https://zenodo.org/records/10821435) · "
                "[BiomedCLIP 模型卡](https://huggingface.co/microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224)")
    st.caption("HF 镜像标注 CC-BY-NC-SA-4.0；Zenodo 标注 CC-BY-NC-4.0。逐图原文许可尚缺。模型卡限定研究用途。")

with experiment_tab:
    st.subheader("真实运行验证")
    if not registry:
        st.info("暂无已注册训练模型；正式实验通过验证后才启用训练模型切换。")
    else:
        st.info("BiomedCLIP 编码器保持冻结，仅训练文本和图像残差投影。默认使用原始模型，可随时回退。")
    for variant in ["infonce","hard"]:
        history_path=ROOT / "outputs/phase2" / variant / "history.json"
        if history_path.exists():
            history=json.loads(history_path.read_text(encoding="utf-8"))
            with st.expander(f"真实训练曲线 · {variant}"):
                st.line_chart([{"epoch":r["epoch"],"train_loss":r["train_loss"],"validation_loss":r["validation_loss"]} for r in history],x="epoch",y=["train_loss","validation_loss"])
                st.caption("训练损失采用 in-batch 候选，验证损失采用完整验证库，分母规模不同；模型选择使用全库配对 Recall。")
    formal=[]
    for split in ["validation","test"]:
        for variant in ["frozen","infonce","hard"]:
            name="baseline_validation" if variant=="frozen" and split=="validation" else f"{variant}_{split}"
            path=ROOT / "outputs/phase2" / f"{name}.json"
            if path.exists():
                report=json.loads(path.read_text(encoding="utf-8"))
                for direction,metrics in report["metrics"].items():
                    formal.append({"模型":variant,"划分":split,"方向":direction,"候选数":report["count"],
                                   **{key:metrics[key] for key in ["recall@1","recall@5","recall@10","mrr","median_rank"]}})
    if formal:
        st.subheader("正式全候选库评价")
        st.dataframe(formal,hide_index=True)
        st.caption("配对指标不是临床相关性。原始官方来源存在论文交叉，已提前按 PMCID 去污染 Train/Validation；Test 保持全量。PMC 预训练重叠无法排除。")
    report_path = cfg["paths"]["outputs"] / "smoke_results.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report.get("model_signature") == service.signature and report.get("manifest_digest") == digest(service.records):
            st.caption("以下是同一小样本库中的原始配对检索指标，仅验证流程，不代表独立测试或医学相关性。PMC 预训练重叠无法排除。")
            st.dataframe([{"方向": direction, **report[direction]}
                          for direction in ["text_to_image", "image_to_text"]], hide_index=True)
        else:
            st.warning("已有报告与当前模型或样本数不一致，请重新运行 smoke。")
    else:
        st.caption("暂无运行评价。请执行 python -m scripts.smoke 生成真实报告。")
    hard_path=ROOT / "outputs/phase2/hard/hard_negative_provenance.json"
    if hard_path.exists():
        with st.expander("真实困难负样本 · 仅来自 Train"):
            hard=json.loads(hard_path.read_text(encoding="utf-8"))
            examples=hard["examples"]
            st.dataframe(examples,hide_index=True)
            chosen=st.selectbox("查看困难负样本图文",range(len(examples)),format_func=lambda i:f"{examples[i]['query_id']} → {examples[i]['negative_id']}")
            example=examples[chosen]
            for column,sample_id,caption in zip(st.columns(2),[example["query_id"],example["negative_id"]],[example["query_caption"],example["negative_caption"]]):
                image=ROOT / "data/phase2/train/images" / f"{sample_id}.png"
                column.image(str(image),width=260); column.write(caption)
            st.caption("已排除正确配对、相同图片、重复图注、同论文和高度疑似正例；其余样本仍可能是医学相关证据。")
    st.write("PCA/UMAP、MMR 与集合感知排序仍属于后续阶段。")
