import assert from 'node:assert/strict';
import cleanup from '../.github/scripts/cleanup-merged-branches.cjs';

const branch=(name,sha=name,protectedBranch=false)=>({name,commit:{sha},protected:protectedBranch});
const pull=(name,sha=name,extra={})=>({
  merged_at:'2026-01-01T00:00:00Z',
  base:{ref:'main',repo:{full_name:'owner/repo'}},
  head:{ref:name,sha,repo:{full_name:'owner/repo'}},
  ...extra
});
const deleted=[];
const branches=[
  branch('main'),branch('merged'),branch('squashed'),branch('unmerged'),branch('protected','protected',true),
  branch('advanced','new-head'),branch('active'),branch('fork'),branch('other-base'),
  branch('changed-during-run'),branch('protected-during-run'),branch('already-gone')
];
const closed=[
  pull('main'),pull('merged'),pull('squashed'),pull('unmerged','unmerged',{merged_at:null}),pull('protected'),
  pull('advanced','old-head'),pull('active'),pull('fork','fork',{head:{ref:'fork',sha:'fork',repo:{full_name:'fork/repo'}}}),
  pull('other-base','other-base',{base:{ref:'develop',repo:{full_name:'owner/repo'}}}),
  pull('changed-during-run'),pull('protected-during-run'),pull('already-gone')
];
const github={
  rest:{
    repos:{
      get:async()=>({data:{default_branch:'main'}}),
      listBranches:()=>{},
      getBranch:async({branch:name})=>{
        if(name==='already-gone')throw Object.assign(new Error('gone'),{status:404});
        const current=branches.find(b=>b.name===name);
        return {data:name==='changed-during-run'?branch(name,'later-head'):
          name==='protected-during-run'?branch(name,name,true):current};
      }
    },
    pulls:{list:()=>{}},
    git:{deleteRef:async({ref})=>{deleted.push(ref);}}
  },
  paginate:async(method,options)=>method===github.rest.repos.listBranches?branches:options.state==='closed'?closed:[pull('active')]
};
const result=await cleanup({github,context:{repo:{owner:'owner',repo:'repo'}},core:{info(){}}});
assert.deepEqual(result,['merged','squashed']);
assert.deepEqual(deleted,['heads/merged','heads/squashed']);
github.rest.repos.getBranch=async()=>{throw Object.assign(new Error('forbidden'),{status:403});};
await assert.rejects(()=>cleanup({github,context:{repo:{owner:'owner',repo:'repo'}},core:{info(){}}}),/forbidden/);
console.log('test-branch-cleanup PASS: exact merged head, squash, default/protected/open/fork/base guards, head race, 404 and API errors');
