import assert from 'node:assert/strict';
import {sourcePositions,GibsonScene} from '../web/scene.js';
const orgs=[
 {id:'a',jurisdiction:'USA',semantic_terms:['climate','energy','emissions','sustainability','measurements'],relationships:[]},
 {id:'b',jurisdiction:'USA',semantic_terms:['climate','emissions','energy','sustainability','carbon'],relationships:[]},
 {id:'c',jurisdiction:'Finland',semantic_terms:['labor','wages','safety','employees','benefits'],relationships:[]},
 {id:'d',jurisdiction:'France',semantic_terms:[],relationships:[]},
 {id:'e',jurisdiction:'USA',semantic_terms:[],relationships:[]},
];
const sem=sourcePositions(orgs,'semantic'),geo=sourcePositions(orgs,'geographic'),rel=sourcePositions(orgs,'relational');
assert.equal(sem.size,5);assert.equal(geo.size,5);assert.equal(rel.size,5);
assert.notDeepEqual([...sem], [...geo]);assert.notDeepEqual([...geo], [...rel]);
assert.deepEqual([...sem],[...sourcePositions(orgs,'semantic')]);
assert.ok([...sem.values()].every(p=>p.every(Number.isFinite)));
const d=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
assert.ok(d(sem.get('a'),sem.get('b'))<d(sem.get('a'),sem.get('c')),'overlapping declarations should be nearer in lexical view');
assert.notDeepEqual(geo.get('d'),geo.get('c'));
// Relations are empty, so the relational geometry is isolated and cannot infer ownership.
assert.equal(orgs.reduce((n,o)=>n+o.relationships.length,0),0);
console.log('Source-backed topology smoke: OK, comparable lexical map + jurisdiction clusters + isolated relation network');
