import path from "node:path";
import { pathToFileURL } from "node:url";

const workspaceDir = process.cwd();
const buildDir = path.join(workspaceDir, "tmp", "presentation_build_20261201");
const skillDir = "C:/Users/suna0/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations";
const { finalizePresentation } = await import(pathToFileURL(path.join(skillDir, "container_tools/artifact_tool_utils.mjs")).href);
const result = await finalizePresentation({
  workspaceDir,
  candidatePath: path.join(buildDir, "candidate.pptx"),
  finalPath: path.join(workspaceDir, "3차발표", "3차발표자료.pptx"),
  pythonExecutable: "C:/Users/suna0/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe",
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry", "--validate-heading-fit"],
  explicitTotalSlideCount: 4,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  fontPolicy: { basis: "design", families: ["Georgia", "Malgun Gothic"], scriptFonts: { ea: "Malgun Gothic" } },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "3차발표자료.validation.json"),
});
console.log(JSON.stringify(result, null, 2));

