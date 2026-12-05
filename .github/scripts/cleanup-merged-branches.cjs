/** Delete only unchanged branches whose exact head was merged into the default branch. */
module.exports = async ({ github, context, core }) => {
  const { owner, repo } = context.repo;
  const fullName = owner + '/' + repo;
  const { data: repository } = await github.rest.repos.get({ owner, repo });
  const defaultBranch = repository.default_branch;
  const branches = await github.paginate(github.rest.repos.listBranches, { owner, repo, per_page: 100 });
  const closed = await github.paginate(github.rest.pulls.list, { owner, repo, state: 'closed', per_page: 100 });
  const open = await github.paginate(github.rest.pulls.list, { owner, repo, state: 'open', per_page: 100 });
  const merged = new Set(closed.filter(p => p.merged_at &&
    p.base.ref === defaultBranch && p.base.repo?.full_name === fullName &&
    p.head.repo?.full_name === fullName
  ).map(p => p.head.ref + ':' + p.head.sha));
  const active = new Set(open.filter(p => p.head.repo?.full_name === fullName).map(p => p.head.ref));
  const deleted = [];
  for (const branch of branches) {
    const sha = branch.commit.sha;
    if (branch.name === defaultBranch || branch.protected || active.has(branch.name) ||
        !merged.has(branch.name + ':' + sha)) continue;
    try {
      // Re-read immediately before deletion: never remove a branch that advanced or became protected.
      const { data: current } = await github.rest.repos.getBranch({ owner, repo, branch: branch.name });
      if (current.protected || current.commit.sha !== sha) {
        core.info('Kept changed/protected branch: ' + branch.name);
        continue;
      }
      await github.rest.git.deleteRef({ owner, repo, ref: 'heads/' + branch.name });
      deleted.push(branch.name);
      core.info('Deleted merged branch: ' + branch.name);
    } catch (error) {
      if (error.status === 404) { core.info('Branch already absent: ' + branch.name); continue; }
      throw error;
    }
  }
  core.info('Deleted ' + deleted.length + ' merged branches; kept ' + defaultBranch + '.');
  return deleted;
};
