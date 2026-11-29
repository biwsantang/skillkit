const { configuration } = require("./config.cjs");
const config = configuration(process.cwd());
const fs = require("node:fs");
const { assertPrepared, resolve, changedFiles, isSkillsPath } = require("./git.cjs");
const event = JSON.parse(fs.readFileSync(process.env.GITHUB_EVENT_PATH, "utf8"));
const pr = event.pull_request;
if (!pr) throw new Error("Expected a pull_request event");
async function validate() {
  if (pr.base.ref === config.releaseBranch) {
    const base = resolve(process.cwd(), `origin/${config.releaseBranch}`);
    if (!changedFiles(process.cwd(), base, pr.head.sha).some(file => isSkillsPath(file, process.cwd()))) {
      console.log("Website-only PR: no skills publication or prepared version required");
      process.exit(0);
    }
    const plan = assertPrepared(process.cwd(), pr.head.sha);
    if (plan.baseSha !== base) throw new Error("main changed since preparation; close this candidate and prepare a new release PR");
    const { planRelease } = await import("./prepare.mjs");
    const result = await planRelease(process.cwd(), base, plan.sourceSha);
    if (result.status !== "ready") throw new Error("Candidate has no qualifying skills release");
    assertPrepared(process.cwd(), pr.head.sha, {
      releaseVersion: result.plan.releaseVersion, previousTag: result.plan.previousTag
    });
    console.log(`Prepared skills ${plan.releaseVersion}: source and plugin versions verified`);
  } else console.log("Integration PR: no publication; release plan is checked on promotion to main");
}
validate().catch(error => { console.error(error.message); process.exitCode = 1; });
