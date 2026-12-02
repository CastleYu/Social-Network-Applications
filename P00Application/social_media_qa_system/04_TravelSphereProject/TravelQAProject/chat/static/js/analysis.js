class AnalysisSelector {
    static BODY = "body";
    static TABLE_BODY = "#analysisTable tbody";
    static DESCRIPTION = "description";
    static GENERATED_AT = "generatedAt";
    static DATASET = "datasetSummary";
    static NOTE = "metricNote";
    static STATUS = "analysisStatus";
    static MULTIMODAL_BODY = "#multimodalTable tbody";
    static MULTIMODAL_DESCRIPTION = "multimodalDescription";
    static MULTIMODAL_GENERATED_AT = "multimodalGeneratedAt";
}


class AnalysisKey {
    static MODELS = "models";
    static DATASET = "dataset";
    static DESCRIPTION = "description";
    static GENERATED_AT = "generated_at";
    static NAME = "name";
    static STATUS = "status";
    static SAMPLE_SIZE = "sample_size";
    static HIT_AT_1 = "hit_at_1";
    static HIT_AT_3 = "hit_at_3";
    static MRR_AT_3 = "mrr_at_3";
    static PRECISION_AT_3 = "precision_at_3";
    static RECALL_AT_3 = "recall_at_3";
    static F1_AT_3 = "f1_at_3";
    static COVERAGE = "coverage";
    static MEAN_LATENCY = "mean_latency_ms";
    static P95_LATENCY = "p95_latency_ms";
    static POSITIVE_COUNT = "positive_count";
    static NEGATIVE_COUNT = "negative_count";
    static METRIC_NOTE = "metric_note";
    static ERROR = "error";
    static MULTIMODAL = "multimodal";
    static MODES = "modes";
    static BOUNDARY = "boundary";
    static NOTE = "note";
}


class AnalysisState {
    static READY = "ready";
    static UNAVAILABLE = "unavailable";
    static LABELS = new Map([
        [AnalysisState.READY, "可用"],
        [AnalysisState.UNAVAILABLE, "不可用"],
    ]);
}


class MetricFormatter {
    static ratio(value) {
        return value == null ? "—" : `${(Number(value) * 100).toFixed(1)}%`;
    }

    static latency(value) {
        return value == null ? "—" : `${Number(value).toFixed(1)} ms`;
    }

    static time(value) {
        if (!value) return "尚未生成";
        return new Intl.DateTimeFormat("zh-CN", {
            dateStyle: "medium",
            timeStyle: "short",
        }).format(new Date(value));
    }
}


class AnalysisApp {
    constructor() {
        this.endpoint = document.querySelector(AnalysisSelector.BODY).dataset.endpoint;
        this.body = document.querySelector(AnalysisSelector.TABLE_BODY);
        this.description = document.getElementById(AnalysisSelector.DESCRIPTION);
        this.generatedAt = document.getElementById(AnalysisSelector.GENERATED_AT);
        this.dataset = document.getElementById(AnalysisSelector.DATASET);
        this.note = document.getElementById(AnalysisSelector.NOTE);
        this.status = document.getElementById(AnalysisSelector.STATUS);
        this.multimodalBody = document.querySelector(AnalysisSelector.MULTIMODAL_BODY);
        this.multimodalDescription = document.getElementById(AnalysisSelector.MULTIMODAL_DESCRIPTION);
        this.multimodalGeneratedAt = document.getElementById(AnalysisSelector.MULTIMODAL_GENERATED_AT);
    }

    async start() {
        try {
            const response = await fetch(this.endpoint);
            if (!response.ok) throw new Error("评估结果请求失败");
            this.render(await response.json());
            this.status.textContent = "评估结果已加载。";
        } catch (error) {
            this.status.textContent = error.message || "评估结果加载失败。";
            this.status.classList.add("error");
        }
    }

    render(payload) {
        this.description.textContent = payload[AnalysisKey.DESCRIPTION] || "";
        this.generatedAt.textContent = `生成时间：${MetricFormatter.time(payload[AnalysisKey.GENERATED_AT])}`;
        this.body.replaceChildren();
        (payload[AnalysisKey.MODELS] || []).forEach((item) => this.row(item));
        this.renderDataset(payload[AnalysisKey.DATASET] || {});
        this.renderMultimodal(payload[AnalysisKey.MULTIMODAL] || {});
    }

    row(item) {
        const row = document.createElement("tr");
        const ready = item[AnalysisKey.STATUS] === AnalysisState.READY;
        const state = AnalysisState.LABELS.get(item[AnalysisKey.STATUS]) || item[AnalysisKey.STATUS];
        row.classList.toggle("unavailable-row", !ready);
        this.cell(row, item[AnalysisKey.NAME]);
        this.cell(row, ready ? state : `${state}：${item[AnalysisKey.ERROR] || "未说明"}`);
        this.cell(row, item[AnalysisKey.SAMPLE_SIZE]);
        this.cell(row, MetricFormatter.ratio(item[AnalysisKey.HIT_AT_1]));
        this.cell(row, MetricFormatter.ratio(item[AnalysisKey.HIT_AT_3]));
        this.cell(row, MetricFormatter.ratio(item[AnalysisKey.MRR_AT_3]));
        this.cell(row, MetricFormatter.ratio(item[AnalysisKey.PRECISION_AT_3]));
        this.cell(row, MetricFormatter.ratio(item[AnalysisKey.RECALL_AT_3]));
        this.cell(row, MetricFormatter.ratio(item[AnalysisKey.F1_AT_3]));
        this.cell(row, MetricFormatter.ratio(item[AnalysisKey.COVERAGE]));
        this.cell(row, MetricFormatter.latency(item[AnalysisKey.MEAN_LATENCY]));
        this.cell(row, MetricFormatter.latency(item[AnalysisKey.P95_LATENCY]));
        this.body.appendChild(row);
    }

    renderDataset(dataset) {
        this.dataset.replaceChildren();
        const items = [
            ["本次样本", dataset[AnalysisKey.SAMPLE_SIZE] ?? 0],
            ["正样本总数", dataset[AnalysisKey.POSITIVE_COUNT] ?? 0],
            ["负样本总数", dataset[AnalysisKey.NEGATIVE_COUNT] ?? 0],
        ];
        items.forEach(([label, value]) => {
            const wrapper = document.createElement("div");
            const term = document.createElement("dt");
            const detail = document.createElement("dd");
            term.textContent = label;
            detail.textContent = String(value);
            wrapper.append(term, detail);
            this.dataset.appendChild(wrapper);
        });
        this.note.textContent = dataset[AnalysisKey.METRIC_NOTE] || "";
    }

    renderMultimodal(multimodal) {
        this.multimodalBody.replaceChildren();
        this.multimodalDescription.textContent = multimodal[AnalysisKey.DESCRIPTION] || "";
        this.multimodalGeneratedAt.textContent = `生成时间：${MetricFormatter.time(multimodal[AnalysisKey.GENERATED_AT])}`;
        (multimodal[AnalysisKey.MODES] || []).forEach((item) => {
            const row = document.createElement("tr");
            this.cell(row, item[AnalysisKey.NAME]);
            this.cell(row, item[AnalysisKey.SAMPLE_SIZE]);
            this.cell(row, MetricFormatter.ratio(item[AnalysisKey.HIT_AT_3]));
            this.cell(row, MetricFormatter.ratio(item[AnalysisKey.COVERAGE]));
            this.cell(row, item[AnalysisKey.BOUNDARY]);
            this.cell(row, item[AnalysisKey.NOTE]);
            this.multimodalBody.appendChild(row);
        });
    }

    cell(row, value) {
        const cell = document.createElement("td");
        cell.textContent = String(value ?? "—");
        row.appendChild(cell);
    }
}


class AnalysisBootstrap {
    static run() {
        new AnalysisApp().start();
    }
}


AnalysisBootstrap.run();
