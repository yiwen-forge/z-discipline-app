document.documentElement.classList.add("js");

const colorStories = {
  red: {
    name: "朱红",
    title: "把喜庆和祝福画在最显眼处",
    text: "朱红常出现在帽饰、衣襟、花脸和吉祥纹样中，热烈醒目，寓意纳福迎喜。"
  },
  yellow: {
    name: "藤黄",
    title: "像阳光一样明亮有精神",
    text: "藤黄常与朱红、墨黑搭配，提亮面部和衣纹，也让人联想到丰收、明亮和活力。"
  },
  green: {
    name: "石绿",
    title: "给泥塑添一口自然的呼吸",
    text: "石绿常出现在叶片、衣饰和装饰纹样中，带来生长、清新与绵延不断的感觉。"
  },
  blue: {
    name: "靛蓝",
    title: "在热烈色彩里留下一分沉静",
    text: "靛蓝常与大面积的红黄形成对比，让画面更稳，也寄托平安、守护和沉着。"
  },
  black: {
    name: "墨黑",
    title: "用一条线收住形与神",
    text: "墨黑常用于勾眉、点睛、描衣纹和压住图案边缘，让夸张的色彩拥有清楚的轮廓。"
  }
};

function initReveal() {
  const elements = Array.from(document.querySelectorAll(".reveal"));
  if (!("IntersectionObserver" in window)) {
    elements.forEach((element) => element.classList.add("in-view"));
    return;
  }
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("in-view");
        observer.unobserve(entry.target);
      });
    },
    { threshold: 0.12 }
  );
  elements.forEach((element) => observer.observe(element));
}

function initProcessTabs() {
  const tabs = Array.from(document.querySelectorAll(".process-tab"));
  const panels = Array.from(document.querySelectorAll(".process-panel"));
  if (!tabs.length || !panels.length) return;

  const activate = (tab) => {
    const step = tab.dataset.step;
    tabs.forEach((item) => {
      const active = item === tab;
      item.classList.toggle("active", active);
      item.setAttribute("aria-selected", active ? "true" : "false");
    });
    panels.forEach((panel) => {
      const active = panel.dataset.panel === step;
      panel.classList.toggle("active", active);
      panel.hidden = !active;
    });
  };

  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => activate(tab));
    tab.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      event.preventDefault();
      const direction = event.key === "ArrowRight" ? 1 : -1;
      const next = tabs[(index + direction + tabs.length) % tabs.length];
      next.focus();
      activate(next);
    });
  });
}

function initColorStudio() {
  const swatches = Array.from(document.querySelectorAll(".color-swatch"));
  const story = document.getElementById("color-story");
  if (!swatches.length || !story) return;

  const render = (colorKey) => {
    const data = colorStories[colorKey];
    if (!data) return;
    swatches.forEach((button) => {
      const active = button.dataset.color === colorKey;
      button.classList.toggle("active", active);
      button.setAttribute("aria-selected", active ? "true" : "false");
    });
    story.replaceChildren();
    const chip = document.createElement("span");
    chip.className = "color-story-chip";
    chip.textContent = data.name;
    const title = document.createElement("h3");
    title.textContent = data.title;
    const text = document.createElement("p");
    text.textContent = data.text;
    story.append(chip, title, text);
  };

  swatches.forEach((button) => {
    button.addEventListener("click", () => render(button.dataset.color));
  });
}

function initQuiz() {
  const questions = Array.from(document.querySelectorAll(".quiz-question"));
  const progressText = document.getElementById("quiz-progress-text");
  const resetButton = document.getElementById("quiz-reset");
  if (!questions.length || !progressText || !resetButton) return;

  const answered = new Set();

  const updateProgress = () => {
    const remaining = questions.length - answered.size;
    progressText.textContent =
      remaining === 0
        ? `已完成 ${questions.length} / ${questions.length}，全部作答`
        : `已完成 ${answered.size} / ${questions.length}`;
  };

  questions.forEach((question) => {
    const answer = question.dataset.answer;
    const buttons = Array.from(question.querySelectorAll(".quiz-options button"));
    const feedback = question.querySelector(".quiz-feedback");

    buttons.forEach((button) => {
      button.addEventListener("click", () => {
        if (answered.has(question)) return;
        answered.add(question);

        const choice = button.dataset.choice;
        const correct = choice === answer;
        buttons.forEach((item) => {
          item.disabled = true;
          if (item.dataset.choice === answer) item.classList.add("correct");
        });
        if (!correct) button.classList.add("wrong");

        feedback.classList.toggle("correct", correct);
        feedback.classList.toggle("wrong", !correct);
        feedback.textContent = correct
          ? "回答正确！这个知识点记住了。"
          : "再想一想：正确选项已经用绿色标出。";
        updateProgress();
      });
    });
  });

  resetButton.addEventListener("click", () => {
    answered.clear();
    questions.forEach((question) => {
      question.querySelectorAll(".quiz-options button").forEach((button) => {
        button.disabled = false;
        button.classList.remove("correct", "wrong");
      });
      const feedback = question.querySelector(".quiz-feedback");
      feedback.textContent = "";
      feedback.classList.remove("correct", "wrong");
    });
    updateProgress();
  });

  updateProgress();
}

document.addEventListener("DOMContentLoaded", () => {
  initReveal();
  initProcessTabs();
  initColorStudio();
  initQuiz();
});
