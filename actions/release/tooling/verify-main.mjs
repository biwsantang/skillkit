import fs from "node:fs";
import { planRelease } from "./prepare.mjs";
import { assertPrepared } from "./git.cjs";

const result = await planRelease(process.cwd(), "HEAD", "HEAD");
if (result.status === "ready") {
  assertPrepared(process.cwd(), "HEAD", {
    releaseVersion: result.plan.releaseVersion, previousTag: result.plan.previousTag
  });
} else if (result.status !== "no-release") throw new Error(`Unexpected publication state: ${result.status}`);
if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `release-required=${result.status === "ready"}\n`);
console.log(result.status === "ready" ? "Prepared release verified before publication" : "No releasable skills changes; publisher skipped");
