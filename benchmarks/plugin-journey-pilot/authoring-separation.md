# Separate authoring layout: personal plugin pilot

A disposable copy of the personal `craft-icon` plugin was used to trial separation. Its plugin and skill `.maintainer/MAINTAINER.md` files were moved to `authoring/docs/craft-icon/`; skill evidence moved to `authoring/results/craft-icon/`. The source personal marketplace was not edited. The copied plugin contains no maintainer directories.

Skillkit targeted check passed specification with an existing catalog-description advisory, passed links, and returned a prose advisory. This is a static source and packaging trial; it does not establish agent behavior. The original marketplace validator's optional `--require-maintainers` still assumes inline `.maintainer` locations and would need updating when a real repository migration is undertaken.
