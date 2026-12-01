import fs from "node:fs/promises";
import path from "node:path";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const root = process.cwd();
const outDir = path.join(root, "tmp", "presentation_build_20261201");
const outputPath = path.join(outDir, "candidate.pptx");
const previewDir = path.join(outDir, "previews");
await fs.mkdir(previewDir, { recursive: true });

const C = {
  bg: "#171521",
  bg2: "#211B2C",
  plum: "#332439",
  gold: "#D5AE70",
  cream: "#F4E9D5",
  muted: "#B9B0C2",
  line: "#514257",
  darkText: "#1A2032",
  lightBg: "#EEF1F9",
};
const FONT_KR = "Malgun Gothic";
const FONT_EN = "Georgia";
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });

function shape(slide, geometry, pos, fill, lineFill = "none", lineWidth = 0) {
  return slide.shapes.add({
    geometry,
    position: pos,
    fill,
    line: { style: "solid", fill: lineFill, width: lineWidth },
  });
}
function text(slide, value, pos, opts = {}) {
  const s = shape(slide, "textbox", pos, "none");
  s.text = value;
  s.text.style = {
    typeface: opts.font ?? FONT_KR,
    fontSize: opts.size ?? "20pt",
    bold: opts.bold ?? false,
    color: opts.color ?? C.cream,
    alignment: opts.align ?? "left",
    verticalAlignment: opts.valign ?? "middle",
    autoFit: "shrinkText",
    wrap: true,
    insets: opts.insets ?? 0,
  };
  return s;
}
function addRule(slide, x, y, width, color = C.line, height = 2) {
  shape(slide, "rect", { left: x, top: y, width, height }, color);
}
async function addImage(slide, file, alt, pos, fit = "contain") {
  const blob = await fs.readFile(file);
  return slide.images.add({ blob, contentType: "image/png", alt, fit, position: pos });
}
async function saveBlob(file, blob) {
  await fs.writeFile(file, new Uint8Array(await blob.arrayBuffer()));
}

const titleArt = path.join(root, "게임파일", "title.png");
const gameplay = path.join(root, "게임파일", "different_game1_after_clean.png");
const auditImage = path.join(root, "3차발표", "통계 이미지.png");

// 1. Cover and agenda
{
  const slide = deck.slides.add();
  slide.background.fill = C.bg;
  text(slide, "2026 2DGP · 3차 발표", { left: 72, top: 58, width: 480, height: 30 }, {
    size: "13pt", bold: true, color: C.gold,
  });
  text(slide, "The Silent\nClue", { left: 72, top: 132, width: 470, height: 154 }, {
    font: FONT_EN, size: "49pt", bold: true, color: C.cream,
  });
  text(slide, "그림 속 숨겨진 진실을 찾아서", { left: 74, top: 292, width: 470, height: 44 }, {
    size: "23pt", bold: true, color: C.gold,
  });
  addRule(slide, 74, 368, 410, C.line, 2);
  text(slide, "발표 순서", { left: 74, top: 394, width: 180, height: 32 }, {
    size: "16pt", bold: true, color: C.muted,
  });
  text(slide, "01  게임 소개\n02  Git 개발 활동 통계\n03  게임 시연", { left: 74, top: 438, width: 440, height: 148 }, {
    size: "20pt", color: C.cream,
  });
  // Subtle gold frame around the game's own title artwork.
  shape(slide, "rect", { left: 610, top: 169, width: 610, height: 348 }, C.bg2, C.gold, 1.5);
  await addImage(slide, titleArt, "The Silent Clue의 탐정 서재 타이틀 배경", {
    left: 616, top: 175, width: 598, height: 336,
  }, "contain");
  slide.speakerNotes.text = "발표 시간: 5초. 게임 제목과 발표 순서를 소개합니다.";
}

// 2. Game overview
{
  const slide = deck.slides.add();
  slide.background.fill = C.bg;
  text(slide, "01  /  GAME OVERVIEW", { left: 72, top: 48, width: 420, height: 28 }, {
    font: FONT_EN, size: "12pt", bold: true, color: C.gold,
  });
  text(slide, "게임 소개", { left: 72, top: 88, width: 480, height: 64 }, {
    size: "34pt", bold: true, color: C.cream,
  });
  addRule(slide, 72, 166, 500, C.line, 2);

  text(slide, "장르", { left: 72, top: 194, width: 120, height: 27 }, {
    size: "15pt", bold: true, color: C.gold,
  });
  text(slide, "틀린 그림 찾기 + 추리", { left: 72, top: 224, width: 490, height: 46 }, {
    size: "24pt", bold: true, color: C.cream,
  });

  text(slide, "게임 진행", { left: 72, top: 302, width: 150, height: 28 }, {
    size: "15pt", bold: true, color: C.gold,
  });
  text(slide, "제한 시간 안에 장면의 변화 6개를 찾아\n증거를 모읍니다. NPC의 진술을 비교한 뒤\n범인을 선택합니다.", { left: 72, top: 334, width: 488, height: 118 }, {
    size: "19pt", color: C.cream,
  });

  text(slide, "조작", { left: 72, top: 478, width: 120, height: 28 }, {
    size: "15pt", bold: true, color: C.gold,
  });
  shape(slide, "roundRect", { left: 72, top: 518, width: 220, height: 92 }, C.bg2, C.line, 1);
  text(slide, "마우스", { left: 92, top: 531, width: 175, height: 30 }, {
    size: "17pt", bold: true, color: C.gold,
  });
  text(slide, "차이점 찾기 · 선택", { left: 92, top: 565, width: 178, height: 28 }, {
    size: "14pt", color: C.cream,
  });
  shape(slide, "roundRect", { left: 312, top: 518, width: 248, height: 92 }, C.bg2, C.line, 1);
  text(slide, "WASD", { left: 332, top: 531, width: 205, height: 30 }, {
    font: FONT_EN, size: "17pt", bold: true, color: C.gold,
  });
  text(slide, "수사 모드 이동", { left: 332, top: 565, width: 205, height: 28 }, {
    size: "14pt", color: C.cream,
  });

  shape(slide, "rect", { left: 622, top: 169, width: 586, height: 348 }, C.bg2, C.gold, 1.5);
  await addImage(slide, gameplay, "증거 수집 모드 실제 게임 화면", {
    left: 628, top: 175, width: 574, height: 336,
  }, "contain");
  text(slide, "증거 수집 모드", { left: 628, top: 530, width: 574, height: 32 }, {
    size: "14pt", color: C.muted, align: "right",
  });
  slide.speakerNotes.text = "발표 시간: 20초. 제한 시간 내 6개의 차이점을 찾고 증거를 모은 뒤 NPC의 증언을 바탕으로 범인을 추리하는 흐름과 마우스/WASD 조작을 소개합니다.";
}

// 3. Git development report, using the exact user-provided image.
{
  const slide = deck.slides.add();
  slide.background.fill = C.lightBg;
  await addImage(slide, auditImage, "Git 개발 활동 보고서 통계 이미지", {
    left: 52, top: 0, width: 1176, height: 720,
  }, "contain");
  slide.speakerNotes.text = "발표 시간: 15초. 2026년 11월 3일부터 12월 1일까지 29일간 총 45회 커밋했습니다. 활동일은 6일이며, 가장 활발했던 날은 11월 17일로 18회 커밋했습니다. 시각 이상 신호는 0건입니다.";
}

// 4. Demo cue: title only, as requested.
{
  const slide = deck.slides.add();
  slide.background.fill = C.bg;
  text(slide, "게임 시연", { left: 0, top: 0, width: 1280, height: 720 }, {
    size: "38pt", bold: true, color: C.cream, align: "center", valign: "middle",
  });
  slide.speakerNotes.text = "발표 시간: 약 50초. 이 제목 화면을 띄운 다음 바로 게임 시연 장면 녹화를 진행합니다. 화면에는 제목만 표시합니다.";
}

for (const [index, slide] of deck.slides.items.entries()) {
  const stem = `slide-${String(index + 1).padStart(2, "0")}`;
  await saveBlob(path.join(previewDir, `${stem}.png`), await deck.export({ slide, format: "png", scale: 1 }));
}
const pptx = await PresentationFile.exportPptx(deck);
await pptx.save(outputPath);
console.log(`Wrote ${outputPath}`);


