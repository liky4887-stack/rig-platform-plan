import {execFileSync} from 'node:child_process';
import {readFile, readdir, stat} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const [front,host]=process.argv.slice(2).map(p=>path.resolve(p));
if(!front||!host)throw new Error('Provide separate, pinned frontend and Hosting Lab checkouts.');
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const pins=await read(path.join(root,'split-release.lock.json'));
assert.equal(pins.version,1);assert.equal(pins.panelContract,'rig-scoped-panels-v1');assert.equal(pins.stage,'branch-candidate');
const git=(dir,...args)=>execFileSync('git',['-C',dir,...args],{encoding:'utf8'}).trim();
for(const [dir,item] of [[front,pins.frontend],[host,pins.hostingLab]]){
 assert.match(item.revision,/^[0-9a-f]{40}$/);
 assert.equal(git(dir,'rev-parse','HEAD'),item.revision);
 const origin=git(dir,'remote','get-url','origin');
 assert.ok(origin===`https://github.com/${item.repository}`||origin===`https://github.com/${item.repository}.git`,origin);
}
const mount=await read(path.join(root,'frontend.lock.json'));
assert.equal(mount.repository,pins.frontend.repository);assert.equal(mount.revision,pins.frontend.revision);
for(const name of Object.keys(mount.files))assert.ok((await stat(path.join(front,name))).isFile(),`Frontend file missing: ${name}`);
const {pointIds,points,sceneVariants}=await import(pathToFileURL(path.join(front,'cloudflare-release/assets/rig_platform/js/rig-scoped-scene-map.mjs')));
const {scopedPanelSpecs}=await import(pathToFileURL(path.join(host,'scoped-rig-panels.mjs')));
const {RIG_DOCTYPES}=await import(pathToFileURL(path.join(host,'rig-doctypes.mjs')));
const {privateRigReferenceDefinition}=await import(pathToFileURL(path.join(host,'rig-private-coverage.mjs')));
assert.deepEqual(pointIds,Object.keys(scopedPanelSpecs));assert.equal(pointIds.length,21);
for(const [i,key] of pointIds.entries()){
 const marker=points[i][0], mapped=scopedPanelSpecs[key];
 if(marker==='Daily Report Activity'||marker==='Daily Report Crew'){
  assert.equal(mapped.doctype,'Daily Report');assert.equal(mapped.child,marker.endsWith('Activity')?'activities':'crew');
 }else assert.equal(mapped.doctype,marker);
}
assert.deepEqual(sceneVariants.wide.size,[1280,714]);assert.deepEqual(sceneVariants.portrait.size,[714,1280]);
const doctypeDir=path.join(root,'apps/rig_platform/rig_platform/rig_platform/doctype');
const docNames=[];
for(const item of await readdir(doctypeDir,{withFileTypes:true}))if(item.isDirectory())docNames.push((await read(path.join(doctypeDir,item.name,`${item.name}.json`))).name);
assert.equal(docNames.length,22);assert.equal(RIG_DOCTYPES.length,20);
assert.deepEqual([...docNames].sort(),[...RIG_DOCTYPES.map(x=>x.doctype),'Daily Report Activity','Daily Report Crew'].sort());
assert.equal(privateRigReferenceDefinition().name,'Rig ERP Reference');
assert.ok(!git(front,'ls-files').split('\n').some(name=>/rig-(landscape|portrait)\.(webp|jpg|png)$/i.test(name)),'Private art not permitted in Github');
console.log(`Candidate only: frontend ${pins.frontend.revision}, Hosting Lab ${pins.hostingLab.revision}; 21 point contracts, 22 existing types, optional private reference (23rd).`);
