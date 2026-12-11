
"use strict";

/* =====================================
   FLEETTRACK PIPELINE REST API
===================================== */

(function () {

    const page = document.getElementById("pipelinePage");

    if (!page) return;

    const latestUrl = page.dataset.latestUrl;
    const resultsUrl = page.dataset.resultsUrl;

    const elements = {
        status: document.getElementById("pipelineApiStatus"),
        error: document.getElementById("pipelineApiError"),
        refresh: document.getElementById("pipelineRefreshButton"),
        executionStatus: document.getElementById("pipelineExecutionStatus"),
        processed: document.getElementById("pipelineProcessedRecords"),
        successful: document.getElementById("pipelineSuccessfulStages"),
        rejected: document.getElementById("pipelineRejectedRecords"),
        duration: document.getElementById("pipelineExecutionTime"),
        table: document.getElementById("pipelineStageTable"),
        analytics: document.getElementById("pipelineAnalyticsContainer"),
        runInfo: document.getElementById("pipelineRunInfoContainer"),
        serverError: document.getElementById("pipelineServerError")
    };

    const stageNames = [
        "Acquire",
        "Validate",
        "Clean",
        "Process",
        "Store",
        "Serve"
    ];

    const currencyFormatter = new Intl.NumberFormat("en-PH", {
        style: "currency",
        currency: "PHP",
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });

    const numberFormatter = new Intl.NumberFormat("en-PH");

    let loading = false;


    /* =====================================
       CUSTOM API ERROR
    ===================================== */

    class PipelineApiError extends Error {

        constructor(message, status = 0, code = "UNKNOWN_ERROR") {

            super(message);

            this.name = "PipelineApiError";
            this.status = status;
            this.code = code;

        }

    }


    /* =====================================
       SAFE DOM UTILITIES
    ===================================== */

    function createElement(tag, className = "", text = "") {

        const element = document.createElement(tag);

        if (className) {
            element.className = className;
        }

        if (text !== "") {
            element.textContent = text;
        }

        return element;

    }

    function createIcon(iconName) {

        const icon = createElement("i", `bi ${iconName}`);

        icon.setAttribute("aria-hidden", "true");

        return icon;

    }

    function formatNumber(value) {

        return Number.isFinite(value)
            ? numberFormatter.format(value)
            : "\u2014";

    }

    function formatMoney(value) {

        return Number.isFinite(value)
            ? currencyFormatter.format(value)
            : "\u2014";

    }

    function formatDuration(value) {

        return Number.isFinite(value)
            ? value.toFixed(3)
            : "\u2014";

    }

    function setConnectionStatus(message, state) {

        elements.status.textContent = message;
        elements.status.dataset.state = state;

    }

    function showError(message) {

        elements.error.textContent = message;
        elements.error.hidden = false;

    }

    function clearError() {

        elements.error.textContent = "";
        elements.error.hidden = true;

    }

    function hideServerError() {

        if (elements.serverError) {
            elements.serverError.hidden = true;
        }

    }


    /* =====================================
       API REQUEST
    ===================================== */

    async function fetchApi(url) {

        const controller = new AbortController();

        const timeout = window.setTimeout(() => {
            controller.abort();
        }, 10000);

        try {

            const response = await fetch(url, {
                method: "GET",
                credentials: "same-origin",
                cache: "no-store",
                headers: {
                    "Accept": "application/json"
                },
                signal: controller.signal
            });

            const contentType =
                response.headers.get("content-type") || "";

            if (!contentType.includes("application/json")) {

                throw new PipelineApiError(
                    "The server returned an unexpected response.",
                    response.status,
                    "INVALID_RESPONSE"
                );

            }

            const payload = await response.json();

            if (!response.ok || payload.success !== true) {

                throw new PipelineApiError(
                    payload.message || "Unable to retrieve data.",
                    response.status,
                    payload.error?.code || "API_ERROR"
                );

            }

            if (!payload.data || typeof payload.data !== "object") {

                throw new PipelineApiError(
                    "The API returned incomplete information.",
                    response.status,
                    "INVALID_DATA"
                );

            }

            return payload.data;

        } catch (error) {

            if (error.name === "AbortError") {

                throw new PipelineApiError(
                    "The request timed out. Please try again.",
                    0,
                    "REQUEST_TIMEOUT"
                );

            }

            throw error;

        } finally {

            window.clearTimeout(timeout);

        }

    }


    /* =====================================
       STATUS BADGES
    ===================================== */

    function createBadge(status, label) {

        const classes = {
            success: "bg-success",
            failed: "bg-danger",
            pending: "bg-secondary"
        };

        const badge = createElement(
            "span",
            `badge ${classes[status] || "bg-secondary"}`
        );

        badge.textContent = label;

        return badge;

    }

    function updateExecutionStatus(execution) {

        let status = "pending";
        let label = "Not Yet Executed";

        if (execution?.status === "success") {

            status = "success";
            label = "Execution Successful";

        } else if (execution?.status === "failed") {

            status = "failed";
            label = "Execution Failed";

        }

        elements.executionStatus.replaceChildren(
            createBadge(status, label)
        );

    }


    /* =====================================
       STATISTICS
    ===================================== */

    function updateStatistics(execution, analytics) {

        elements.processed.textContent = analytics
            ? formatNumber(analytics.record_count)
            : "\u2014";

        elements.successful.textContent = execution
            ? `${execution.successful_stages}/6`
            : "0/6";

        elements.rejected.textContent = execution
            ? formatNumber(execution.rejected_count)
            : "\u2014";

        elements.duration.textContent = execution
            ? `${formatDuration(execution.duration_ms)} ms`
            : "\u2014";

    }


    /* =====================================
       WORKFLOW CARDS
    ===================================== */

    function updateWorkflow(stages) {

        const cards = page.querySelectorAll(
            "[data-pipeline-stage]"
        );

        cards.forEach(card => {

            const stage = stages.find(item =>
                item.name === card.dataset.pipelineStage
            );

            const status = stage?.status || "pending";

            card.classList.remove(
                "pipeline-success",
                "pipeline-failed",
                "pipeline-pending"
            );

            card.classList.add(`pipeline-${status}`);

            const oldBadge = card.querySelector(".badge");

            if (oldBadge) {
                oldBadge.remove();
            }

            const labels = {
                success: "Completed",
                failed: "Failed",
                pending: "Not Executed"
            };

            card.appendChild(
                createBadge(status, labels[status])
            );

        });

    }


    /* =====================================
       STAGE EXECUTION TABLE
    ===================================== */

    function updateStageTable(stages) {

        const tbody = elements.table.querySelector("tbody");

        const fragment = document.createDocumentFragment();

        stages.forEach(stage => {

            const row = createElement("tr");

            const nameCell = createElement("td");

            nameCell.appendChild(
                createElement("strong", "", stage.name)
            );

            row.appendChild(nameCell);

            const values = [
                formatNumber(stage.input_count),
                formatNumber(stage.output_count),
                formatNumber(stage.rejected_count),
                formatDuration(stage.duration_ms)
            ];

            values.forEach(value => {

                row.appendChild(
                    createElement("td", "", value)
                );

            });

            const statusCell = createElement("td");

            const labels = {
                success: "Success",
                failed: "Failed",
                pending: "Not Executed"
            };

            statusCell.appendChild(
                createBadge(
                    stage.status,
                    labels[stage.status]
                )
            );

            row.appendChild(statusCell);

            fragment.appendChild(row);

        });

        tbody.replaceChildren(fragment);

    }


    /* =====================================
       PANEL UTILITIES
    ===================================== */

    function createPanel(title, description, iconName) {

        const panel = createElement(
            "section",
            "panel pipeline-section"
        );

        const header = createElement("div", "panel-header");
        const heading = createElement("div");

        heading.appendChild(
            createElement("h3", "", title)
        );

        heading.appendChild(
            createElement("p", "", description)
        );

        header.appendChild(heading);

        if (iconName) {

            const icon = createElement("div", "panel-icon");

            icon.appendChild(createIcon(iconName));

            header.appendChild(icon);

        }

        panel.appendChild(header);

        return panel;

    }


    /* =====================================
       EXPENSE ANALYTICS
    ===================================== */

    function createExpenseItem(label, amount, records, color) {

        const item = createElement(
            "div",
            "pipeline-expense-item"
        );

        item.appendChild(
            createElement("span", "", label)
        );

        item.appendChild(
            createElement(
                "strong",
                color,
                formatMoney(amount)
            )
        );

        item.appendChild(
            createElement(
                "small",
                "",
                `${formatNumber(records)} records`
            )
        );

        return item;

    }

    function safePercentage(value) {

        return Number.isFinite(value)
            && value >= 0
            && value <= 100
            ? value
            : 0;

    }

    function createExpenseChart(summary) {

        const fuel = safePercentage(summary.fuel_percentage);

        const maintenance = safePercentage(
            summary.maintenance_percentage
        );

        const chart = createElement(
            "div",
            "pipeline-expense-chart"
        );

        const track = createElement(
            "div",
            "pipeline-chart-track"
        );

        track.setAttribute("role", "img");

        track.setAttribute(
            "aria-label",
            `Fuel ${fuel} percent, maintenance ${maintenance} percent`
        );

        const fuelSegment = createElement(
            "div",
            "pipeline-chart-fuel"
        );

        const maintenanceSegment = createElement(
            "div",
            "pipeline-chart-maintenance"
        );

        fuelSegment.style.width = `${fuel}%`;
        maintenanceSegment.style.width = `${maintenance}%`;

        track.append(fuelSegment, maintenanceSegment);

        chart.appendChild(track);

        const legend = createElement(
            "div",
            "pipeline-chart-legend"
        );

        const fuelLabel = createElement(
            "span",
            "text-primary"
        );

        fuelLabel.append(
            createIcon("bi-square-fill"),
            ` Fuel: ${fuel}%`
        );

        const maintenanceLabel = createElement(
            "span",
            "text-warning"
        );

        maintenanceLabel.append(
            createIcon("bi-square-fill"),
            ` Maintenance: ${maintenance}%`
        );

        legend.append(fuelLabel, maintenanceLabel);

        chart.appendChild(legend);

        return chart;

    }

    function updateAnalytics(analytics) {

        if (!analytics) {

            const panel = createElement(
                "section",
                "panel pipeline-section"
            );

            const empty = createElement("div", "empty-chart");

            empty.appendChild(createIcon("bi-bar-chart"));

            empty.appendChild(
                createElement(
                    "strong",
                    "",
                    "No verified analytics available"
                )
            );

            empty.appendChild(
                createElement(
                    "span",
                    "",
                    "Complete a successful pipeline execution to generate expense analytics."
                )
            );

            panel.appendChild(empty);

            elements.analytics.replaceChildren(panel);

            return;

        }

        const summary = analytics.summary;

        const panel = createPanel(
            "Processed Expense Summary",
            "Results generated by the latest pipeline run",
            "bi-bar-chart-line"
        );

        const grid = createElement(
            "div",
            "pipeline-expense-grid"
        );

        grid.append(

            createExpenseItem(
                "Fuel Expenses",
                summary.fuel_expense,
                summary.fuel_records,
                "text-primary"
            ),

            createExpenseItem(
                "Maintenance Expenses",
                summary.maintenance_expense,
                summary.maintenance_records,
                "text-warning"
            ),

            createExpenseItem(
                "Combined Expenses",
                summary.combined_expense,
                summary.total_records,
                "text-success"
            )

        );

        panel.appendChild(grid);

        if (summary.combined_expense > 0) {

            panel.appendChild(
                createExpenseChart(summary)
            );

        }

        if (summary.totals_verified === true) {

            const verification = createElement(
                "div",
                "pipeline-verification text-success"
            );

            verification.append(
                createIcon("bi-shield-check"),
                " Expense calculations successfully verified."
            );

            panel.appendChild(verification);

        }

        elements.analytics.replaceChildren(panel);

    }


    /* =====================================
       EXECUTION INFORMATION
    ===================================== */

    function updateRunInfo(execution) {

        if (!execution) {

            elements.runInfo.replaceChildren();

            return;

        }

        const panel = createPanel(
            "Latest Execution Information",
            "Pipeline monitoring and traceability"
        );

        const info = createElement(
            "div",
            "pipeline-run-info"
        );

        const fields = [

            ["Execution ID", execution.run_id],

            ["Started At (UTC)", execution.started_at],

            ["Finished At (UTC)", execution.finished_at],

            ["Failed Stages", execution.failed_stages]

        ];

        fields.forEach(([label, value]) => {

            const item = createElement("div");

            item.appendChild(
                createElement("span", "", label)
            );

            item.appendChild(
                createElement(
                    "strong",
                    "",
                    String(value ?? "\u2014")
                )
            );

            info.appendChild(item);

        });

        panel.appendChild(info);

        elements.runInfo.replaceChildren(panel);

    }


    /* =====================================
       EMPTY EXECUTION STATE
    ===================================== */

    function createPendingStages() {

        return stageNames.map(name => ({

            name: name,
            status: "pending",
            input_count: 0,
            output_count: 0,
            rejected_count: 0,
            duration_ms: null

        }));

    }

    function renderEmptyState() {

        const stages = createPendingStages();

        updateExecutionStatus(null);
        updateStatistics(null, null);
        updateWorkflow(stages);
        updateStageTable(stages);
        updateAnalytics(null);
        updateRunInfo(null);

    }


    /* =====================================
       RESPONSE VALIDATION
    ===================================== */

    function validateExecution(data) {

        const execution = data.execution;

        const validStages =
            Array.isArray(data.stages) &&
            data.stages.length === 6 &&
            data.stages.every((stage, index) =>

                stage.name === stageNames[index] &&

                ["success", "failed", "pending"]
                    .includes(stage.status)

            );

        if (

            !execution ||

            typeof execution.run_id !== "string" ||

            !["success", "failed"].includes(execution.status) ||

            !validStages

        ) {

            throw new PipelineApiError(
                "Invalid pipeline execution information.",
                0,
                "INVALID_EXECUTION"
            );

        }

    }

    function validateAnalytics(analytics) {

        const summary = analytics.summary;

        const fields = [

            "fuel_expense",
            "maintenance_expense",
            "combined_expense",
            "fuel_records",
            "maintenance_records",
            "total_records",
            "fuel_percentage",
            "maintenance_percentage"

        ];

        if (

            !summary ||

            summary.totals_verified !== true ||

            !fields.every(field =>
                Number.isFinite(summary[field]) &&
                summary[field] >= 0
            ) ||

            !Number.isInteger(analytics.record_count) ||

            analytics.record_count < 0 ||

            analytics.record_count !== summary.total_records

        ) {

            throw new PipelineApiError(
                "The analytics could not be verified.",
                0,
                "INVALID_ANALYTICS"
            );

        }

    }


    /* =====================================
       CONSISTENT API RETRIEVAL
    ===================================== */

    async function loadPipelineData() {

        // Retry once if a new execution finishes
        // between the two API requests.

        for (let attempt = 0; attempt < 2; attempt++) {

            const latest = await fetchApi(latestUrl);

            validateExecution(latest);

            if (latest.execution.status === "failed") {

                return {
                    latest: latest,
                    analytics: null
                };

            }

            let analytics;

            try {

                analytics = await fetchApi(resultsUrl);

            } catch (error) {

                if (

                    error.status === 409 &&

                    attempt === 0

                ) {

                    continue;

                }

                throw error;

            }

            if (

                latest.execution.run_id !== analytics.run_id

            ) {

                if (attempt === 0) {
                    continue;
                }

                throw new PipelineApiError(
                    "Pipeline data changed during retrieval. Please refresh again.",
                    0,
                    "RUN_MISMATCH"
                );

            }

            validateAnalytics(analytics);

            return {
                latest: latest,
                analytics: analytics
            };

        }

        throw new PipelineApiError(
            "Unable to retrieve a consistent pipeline execution.",
            0,
            "RUN_MISMATCH"
        );

    }


    /* =====================================
       RENDER API DATA
    ===================================== */

    function renderPipelineData(data) {

        const execution = data.latest.execution;
        const stages = data.latest.stages;
        const analytics = data.analytics;

        updateExecutionStatus(execution);

        updateStatistics(execution, analytics);

        updateWorkflow(stages);

        updateStageTable(stages);

        updateAnalytics(analytics);

        updateRunInfo(execution);

    }


    /* =====================================
       USER-FRIENDLY ERROR HANDLING
    ===================================== */

    function getFriendlyError(error) {

        if (error.status === 401) {

            return "Your session has expired. Please sign in again.";

        }

        if (error.status === 403) {

            return "You do not have permission to access pipeline data.";

        }

        if (error.status === 503) {

            return "Verified pipeline data is temporarily unavailable. Please try again.";

        }

        if (error.code === "REQUEST_TIMEOUT") {

            return "The connection timed out. Please try again.";

        }

        if (error.code === "RUN_MISMATCH") {

            return "Pipeline data changed during retrieval. Please refresh again.";

        }

        if (error instanceof TypeError) {

            return "Unable to connect to FleetTrack. Check your connection and try again.";

        }

        return "Unable to retrieve pipeline information. Please try again.";

    }


    /* =====================================
       REFRESH PIPELINE DATA
    ===================================== */

    async function refreshPipeline() {

        if (loading) return;

        loading = true;

        elements.refresh.disabled = true;

        elements.refresh.classList.add("is-loading");

        elements.refresh.querySelector("span").textContent =
            "Refreshing...";

        clearError();

        setConnectionStatus(
            "Retrieving the latest pipeline information...",
            "loading"
        );

        try {

            const data = await loadPipelineData();

            renderPipelineData(data);

            hideServerError();

            if (data.latest.execution.status === "failed") {

                setConnectionStatus(
                    "Connected. The latest pipeline execution failed.",
                    "warning"
                );

                showError(
                    "The latest pipeline execution failed. Run the pipeline again to generate verified analytics."
                );

            } else {

                const refreshedAt = new Date()
                    .toLocaleTimeString("en-PH");

                setConnectionStatus(
                    `Connected to FleetTrack API. Last refreshed: ${refreshedAt}`,
                    "success"
                );

            }

        } catch (error) {

            hideServerError();

            if (

                error.status === 404 &&

                error.code === "PIPELINE_NOT_EXECUTED"

            ) {

                renderEmptyState();

                setConnectionStatus(
                    "Connected. No completed pipeline execution found.",
                    "warning"
                );

            } else {

                renderEmptyState();

                elements.executionStatus.replaceChildren(
                    createBadge("pending", "Data Unavailable")
                );

                setConnectionStatus(
                    "Unable to retrieve current pipeline data.",
                    "error"
                );

                showError(getFriendlyError(error));

                console.error(
                    "FleetTrack pipeline API request failed:",
                    error.code || error.name
                );

            }

        } finally {

            loading = false;

            elements.refresh.disabled = false;

            elements.refresh.classList.remove("is-loading");

            elements.refresh.querySelector("span").textContent =
                "Refresh Data";

        }

    }


    /* =====================================
       INITIALIZATION
    ===================================== */

    elements.refresh.addEventListener(
        "click",
        refreshPipeline
    );

    refreshPipeline();

})();
