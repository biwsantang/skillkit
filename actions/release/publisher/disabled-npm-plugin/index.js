// This marketplace action deliberately excludes npm publication and its CLI.
// Every npm lifecycle fails explicitly if a future configuration enables it.
function rejectNpmPublication() {
  throw new Error('This marketplace action supports GitHub releases only; npm publication is disabled');
}
export { rejectNpmPublication as verifyConditions, rejectNpmPublication as prepare,
  rejectNpmPublication as publish, rejectNpmPublication as addChannel };
