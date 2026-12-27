import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const source = readFileSync(new URL('../site/assets/marketing-analytics.js', import.meta.url), 'utf8');
const idDeclaration = /const measurementId = (?:null|'G-[A-Z0-9]+');/;
assert.match(source, idDeclaration);
const disabled = source.replace(idDeclaration, 'const measurementId = null;');
const configured = source.replace(idDeclaration, "const measurementId = 'G-TESTONLY123';");
const fakeId = 'G-TESTONLY123';
const base = 'https://www.heycapa.com';
function fixture({script = configured, origin = base, pathname = '/ko/', search = '', hash = ''} = {}) {
  let onChange, reloads = 0;
  const appended = [], button = {checked:true, addEventListener:(kind, cb)=>{assert.equal(kind,'change');onChange=cb;}};
  const label = {hidden:true, querySelector:()=>button};
  const window = {};
  const document = {querySelector:()=>label, createElement:()=>({}), head:{append:x=>appended.push(x)}};
  vm.runInNewContext(script, {window, document, location:{origin, pathname, search, hash, reload:()=>reloads++}});
  return {window, label, button, appended, change(v){button.checked=v;onChange?.();}, reloads:()=>reloads};
}
test('unconfigured production source and invalid context do not load tags', () => {
  for (const opt of [{script:disabled},{origin:'https://example.invalid'},{pathname:'/account/delete/'},{search:'?invite=abc'},{hash:'#sensitive'}]) {
    const f=fixture(opt);f.change(true);assert.equal(f.appended.length,0);assert.equal(f.label.hidden,true);assert.equal(f.window.dataLayer,undefined);
  }
});
test('consent is off by default; explicit opt-in sends only canonical page data',()=>{
  const f=fixture();assert.equal(f.label.hidden,false);assert.equal(f.button.checked,false);assert.equal(f.appended.length,0);
  f.change(true);f.change(true);assert.equal(f.appended.length,1);assert.equal(f.appended[0].referrerPolicy,'no-referrer');
  const commands=JSON.parse(JSON.stringify(f.window.dataLayer.map(x=>Array.from(x))));
  assert.deepEqual(commands[0],['consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'}]);
  assert.equal(commands[1][2].analytics_storage,'granted');assert.equal(commands[1][2].ad_storage,'denied');
  assert.equal(commands[2][1].page_referrer,'');assert.equal(commands[2][1].page_location,base+'/ko/');
  assert.equal(commands[2][1].ignore_referrer,true);assert.equal(commands[2][1].cookie_domain,'none');assert.equal(commands[2][1].cookie_expires,0);
  assert.equal(commands[2][1].allow_google_signals,false);assert.equal(commands[2][1].allow_ad_personalization_signals,false);
  assert.deepEqual(commands[4],['config',fakeId,{send_page_view:false}]);
  assert.deepEqual(commands[5],['event','page_view',{send_to:fakeId,page_location:base+'/ko/',page_referrer:''}]);
  f.change(false);assert.equal(f.window['ga-disable-'+fakeId],true);assert.equal(f.reloads(),1);
  const nextVisit=fixture();assert.equal(nextVisit.appended.length,0);assert.equal(nextVisit.button.checked,false);
});
