const upload = document.querySelector("#upload");
const lookup = document.querySelector("#lookup");

function element(tag, value, className = "") {
  const node = document.createElement(tag);
  node.textContent = value;
  node.className = className;
  return node;
}

async function api(url, options) {
  const response = await fetch(url, options);
  const payload = await response.json();
  if (response.ok) return payload;
  const detail = payload.detail;
  const message = typeof detail === "string" ? detail : detail?.message;
  const error = new Error(message || "Проверьте поля и повторите запрос.");
  error.submissionId = detail?.submission_id;
  if (typeof detail?.reason === "string") error.message += " " + detail.reason;
  throw error;
}

function renderSubmission(submission, report) {
  const card = element("article", "");
  card.append(element("h3", submission.student));
  const status = report?.status ?? "pending";
  const labels = { passed: "Проверка пройдена", failed: "Проверка не пройдена", pending: "Ожидает анализа" };
  card.append(element("strong", labels[status], status));
  const link = element("a", submission.filename);
  link.href = "/submissions/" + encodeURIComponent(submission.id) + "/artifact";
  const metadata = element("p", new Date(submission.submitted_at).toLocaleString("ru-RU") + " · ");
  metadata.append(link);
  card.append(metadata);
  if (!report) {
    card.append(retryButton(submission.id, (result) => card.replaceWith(renderSubmission(submission, result))));
    return card;
  }
  const log = element("ul", "");
  for (const check of report.checks) {
    log.append(element("li", check.detail, check.passed ? "passed" : "failed"));
  }
  card.append(log);
  return card;
}

function retryButton(submissionId, onSuccess) {
  const wrapper = element("div", "");
  const button = element("button", "Запросить анализ");
  const status = element("p", "");
  status.setAttribute("role", "status");
  button.addEventListener("click", async () => {
    button.disabled = true;
    status.textContent = "";
    try {
      onSuccess(await api("/submissions/" + encodeURIComponent(submissionId) + "/analyze", {method: "POST"}));
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
  wrapper.append(button, status);
  return wrapper;
}

upload.addEventListener("submit", async (event) => {
  event.preventDefault();
  const result = document.querySelector("#upload-result");
  const button = upload.querySelector("button");
  button.disabled = true;
  result.textContent = "Проверяем работу…";
  try {
    const report = await api("/submissions", {method: "POST", body: new FormData(upload)});
    result.replaceChildren(renderSubmission(report.submission, report));
  } catch (error) {
    result.replaceChildren(element("p", error.message, "error"));
    if (error.submissionId) {
      result.append(element("p", "ID сдачи · " + error.submissionId));
      result.append(retryButton(error.submissionId, (report) => {
        result.replaceChildren(renderSubmission(report.submission, report));
      }));
    }
  } finally {
    button.disabled = false;
  }
});

lookup.addEventListener("submit", async (event) => {
  event.preventDefault();
  const result = document.querySelector("#reports");
  const button = lookup.querySelector("button");
  button.disabled = true;
  result.textContent = "Загружаем сводку…";
  try {
    const id = encodeURIComponent(new FormData(lookup).get("assignment_id"));
    const summary = await api("/assignments/" + id + "/reports");
    result.replaceChildren(element("p", [
      "Всего " + summary.total, "Пройдено " + summary.passed,
      "Не пройдено " + summary.failed, "Ожидает " + summary.pending,
    ].join(" · ")));
    const reportsById = new Map(summary.reports.map((report) => [report.submission.id, report]));
    for (const submission of summary.submissions) {
      result.append(renderSubmission(submission, reportsById.get(submission.id)));
    }
  } catch (error) {
    result.replaceChildren(element("p", error.message, "error"));
  } finally {
    button.disabled = false;
  }
});
