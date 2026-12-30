// From repository root, after exporting registry.json and building the TypeScript SDK.
import {home, guides, about, story, founder} from './routes.mjs';
import {execFileSync} from 'node:child_process';
import {copyFileSync, readFileSync, writeFileSync, mkdirSync, rmSync, lstatSync} from 'node:fs';
import {Registry, identify} from '../sdk/typescript/dist/index.js';

const read = path => readFileSync(path, 'utf8');
function publicText(path) {
  let current = '.';
  for (const part of path.split('/')) {
    current += '/' + part;
    if (lstatSync(current).isSymbolicLink()) throw Error('Symlink in public input '+path);
  }
  return read(path);
}
const registry = Registry.load('registry.json');
const data = JSON.parse(read('registry.json'));
const count = registry.selectors().length;
if (!count || data.definitions.length !== count) throw Error('Incomplete snapshot');
const scenarios = JSON.parse(execFileSync('python', ['examples/governance/run.py', '--json'], {encoding:'utf8'}));
const origin = 'https://idemify.org';
const repo = 'https://github.com/emgould/idemify';
const source = path => new URL(path, repo + '/blob/main/').href;
const routes = [home, about, story, ...guides];
const person = {'@type':'Person', '@id':origin+'/about/#founder', name:founder.name,
  url:origin+'/about/#founder', sameAs:[founder.github]};
const url = route => origin + '/' + (route.slug ? route.slug + '/' : '');
const escape = text => text.replaceAll('&','&amp;').replaceAll('<','&lt;')
  .replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const link = (href, label) => `<a href="${escape(href)}">${escape(label)}</a>`;
const page = read('site/template.html')
  .replace('<html lang="en">', () => '<html lang="en">\n<!--\n'+read('LICENSE')+'\n-->')
  .replace('<!--FOUNDER-->', () => link(founder.github,founder.name))
  .replace('<!--LOGO-->', () => read('assets/logo.svg'))
  .replace('/*CONSTRUCTOR*/', () => identify.toString())
  .replace('/*GOVERNANCE*/', () => JSON.stringify(scenarios).replaceAll('<','\\u003c'))
  .replace('/*SNAPSHOT*/', () => JSON.stringify(data.definitions).replaceAll('<','\\u003c'))
  .replaceAll('DEFINITION_COUNT', String(count));

const list = items => '<ul>' + items.map(item => '<li>'+item+'</li>').join('') + '</ul>';
const markdownLink = (href, label) => `- [${label}](${href})`;
const documents = ['specifications/RESOURCE-IDENTIFICATION.md',
  'specifications/COORDINATION-PROTOCOL.md', 'specifications/CPS-HTTP.md'];
const snippets = new Set(['sdk/python/example.py', 'sdk/typescript/example.ts',
  'sdk/go/examples/identify/main.go', 'sdk/rust/examples/identify.rs']);

for (const field of ['slug', 'title', 'description']) {
  if (new Set(routes.map(r => r[field])).size !== routes.length) throw Error('Duplicate '+field);
}
const bySlug = new Map(guides.map(g => [g.slug, g]));
for (const route of routes.slice(1)) {
  if (!/^[a-z]+(-[a-z]+)*$/.test(route.slug)) throw Error('Invalid slug '+route.slug);
}
for (const g of guides) {
  if (!/^[a-z]+$/.test(g.demo) ||
      !g.related.every(slug => bySlug.has(slug))) throw Error('Invalid route '+g.slug);
  for (const path of g.sources) {
    if (!/^[.\w/-]+$/.test(path) || path.split('/').some(s => !s || s === '.' || s === '..')
        || !lstatSync(path).isFile()) throw Error('Invalid source '+path);
  }
}

function head(route) {
  const {title, description, slug} = route;
  const canonical = url(route);
  const site = {'@id': origin+'/#website'};
  const project = {'@id': origin+'/#project'};
  const type = route === about ? 'AboutPage' : route === story ? 'Article' : 'TechArticle';
  const graph = slug ? [
    {'@type':type, '@id':canonical+(route === about ? '#page' : '#article'),
      ...(route === story ? {author:person} : {}),
      ...(route === about ? {mentions:person} : {}),
      url:canonical, headline:route.h1,
      description, isPartOf:site, about:project},
    {'@type':'BreadcrumbList', '@id':canonical+'#breadcrumbs', itemListElement:
      [home,route].map((r,i) => ({'@type':'ListItem', position:i+1,
        name:i ? title : 'Idemify', item:url(r)}))},
  ] : [
    {...site, '@type':'WebSite', name:'Idemify', url:canonical, about:project},
    {...project, '@type':'SoftwareSourceCode', name:'Idemify', codeRepository:repo, creator:person,
      license:source('LICENSE'), programmingLanguage:['Rust','Go','TypeScript','Python']},
  ];
  const alt = 'Idemify — Two agents. One shared file ID. idemify:file/google.com/items/abc';
  const image = origin+'/social.png';
  const og = {title, description, url:canonical, type:slug && route !== about?'article':'website', image,
    'image:width':'1200', 'image:height':'630', 'image:alt':alt};
  const twitter = {card:'summary_large_image', title, description, image, 'image:alt':alt};
  const tags = (attr, prefix, values) => Object.entries(values).map(([k,v]) =>
    `<meta ${attr}="${prefix}${k}" content="${escape(v)}">`).join('\n');
  return `<title>${escape(title)}</title>
<link rel="canonical" href="${canonical}">
<link rel="icon" type="image/svg+xml" href="${slug?'..':'.'}/logo.svg">
${tags('name','',{description})}
${tags('property','og:',og)}
${tags('name','twitter:',twitter)}
<script type="application/ld+json">${JSON.stringify({'@context':'https://schema.org','@graph':graph}).replaceAll('<','\\u003c')}</script>`;
}

const outputs = new Map();
const directory = guides.map(g => link('./'+g.slug+'/',g.title)).join('\n');
outputs.set('index.html',page.replace('<!--HEAD-->',()=>head(home))
  .replace('<!--GUIDES-->',()=>`<section class="wrap pad" id="guides"><div class="tag">Developer guides</div>
<h2>Working with Idemify</h2><div class="links">${directory}</div></section>`));

// Reuse the template shell without the interactive main, script or embedded registry.
if (!page.includes('<main id="home">') || !page.includes('<footer class="wrap row">'))
  throw Error('Missing template shell');
const header = page.slice(0,page.indexOf('<main'))
  .replaceAll('href="./','href="../').replaceAll('href="#','href="../#');
const footer = page.slice(page.indexOf('<footer'),page.indexOf('</footer>')+9)
  .replaceAll('href="./','href="../');
const overview = 'Idemify is an open draft standard for identifying resources offline. Hosts enforce permissions. Exclusive coordination requires participating writers to share a key, namespace and authority. Examples use synthetic data.';
const index = ['# Idemify', overview, 'Experimental discovery index.',
  '## Project', markdownLink(url(about),about.title), markdownLink(url(story),story.title),
  markdownLink(founder.github,founder.name+' on GitHub'), '## Developer guides',
  guides.map(g => markdownLink(url(g),g.title)).join('\n'), '## Reference',
  [markdownLink(origin+'/registry.json','Registry snapshot'),
    ...['sdk/README.md','README.md#reference-implementations','CONTRIBUTING.md','AGENTS.md',...documents]
      .map(path => markdownLink(source(path),path))].join('\n')].join('\n\n')+'\n';
const full = [index];
for (const route of [about,story]) {
  const isAbout = route === about;
  const links = isAbout ? [
    [story,story.h1], [repo+'/issues','Open an issue on GitHub'],
    [source('registry/CONTRIBUTING.md'),'Propose a definition'],
    [source('GOVERNANCE.md'),'Read the governance model'],
  ] : [
    [about,'About Idemify'], [source('MANIFESTO.md'),'Read the founding manifesto'],
    [repo+'/issues','Share a counterexample'],
  ];
  const byline = isAbout ? 'Founder and Founding Steward' : 'By';
  const lead = route.lead ?? route.description;
  const opening = route.opening ?? [];
  const sections = route.sections.map(([heading,...paragraphs]) =>
    '<h2>'+escape(heading)+'</h2>'+paragraphs.map(p => '<p>'+escape(p)+'</p>').join('')).join('\n');
  outputs.set(route.slug+'/index.html',header.replace('<!--HEAD-->',()=>head(route))+`
<main class="wrap guide">
<div>${link('../','Idemify')} / ${escape(route.title)}</div>
<h1>${escape(route.h1)}</h1>
<div class="byline" id="founder">${byline} ${escape(founder.name)} · ${link(founder.github,'GitHub ↗')}</div>
<p class="lead">${escape(lead)}</p>
${opening.map((line,i) => i === opening.length-1
  ? '<p><strong>'+escape(line)+'</strong></p>' : '<p>'+escape(line)+'</p>').join('\n')}
${sections}
<div class="actions">${links.map(([target,label]) =>
  link(typeof target === 'string' ? target : '../'+target.slug+'/',label)).join('')}</div>
</main>${footer}\n`);
  full.push(['# '+route.h1,url(route),byline+' '+founder.name,lead,...opening,
    ...route.sections.flatMap(([heading,...paragraphs]) => ['## '+heading,...paragraphs]),
    ...links.map(([target,label]) => markdownLink(typeof target === 'string' ? target : url(target),label))
  ].join('\n\n'));
}
for (const g of guides) {
  const html = [], text = ['# '+g.h1,url(g),g.description];
  for (const block of g.content) {
    if (typeof block === 'string') {
      html.push('<p>'+escape(block)+'</p>');
      text.push(block);
      continue;
    }
    let {file, code, command} = block;
    if (file) {
      if (!snippets.has(file)) throw Error('Unknown SDK source '+file);
      code = publicText(file).trimEnd();
      const dir = file.split('/').slice(0,2).join('/');
      html.push('<h2>'+link(source(file),file)+'</h2><pre>'+escape('cd '+dir+'\n'+command)+'</pre>');
      text.push('## '+file,source(file),'~~~sh\ncd '+dir+'\n'+command+'\n~~~');
    }
    html.push('<pre><code>'+escape(code)+'</code></pre>');
    text.push('~~~\n'+code+'\n~~~');
  }
  const demo = '#'+g.demo;
  const related = g.related.map(slug => bySlug.get(slug));
  outputs.set(g.slug+'/index.html',header.replace('<!--HEAD-->',()=>head(g))+`
<main class="wrap guide">
<div>${link('../','Idemify')} / ${escape(g.title)}</div>
<h1>${escape(g.h1)}</h1><p class="lead">${escape(g.description)}</p>
${html.join('\n')}
<a class="btn primary" href="../${demo}">Try the demo →</a>
<h2>Sources</h2>${list(g.sources.map(path => link(source(path),path)))}
<h2>Related guides</h2>${list(related.map(r => link('../'+r.slug+'/',r.title)))}
</main>${footer}\n`);
  text.push(markdownLink(url(home)+demo,'Try the demo'),
    ...g.sources.map(path => markdownLink(source(path),path)),
    ...related.map(r => markdownLink(url(r),r.title)));
  full.push(text.join('\n\n'));
}
for (const path of documents) {
  const body = publicText(path).replace(/\]\(([^)\s]+)\)/g, (_,href) =>
    ']('+new URL(href,source(path)).href+')');
  full.push('Source: '+source(path)+'\n\n'+body);
}
outputs.set('llms.txt', index);
outputs.set('llms-full.txt', [...full,source('LICENSE'),read('LICENSE')].join('\n\n'));
outputs.set('robots.txt', 'User-agent: *\nAllow: /\nSitemap: '+origin+'/sitemap.xml\n');
outputs.set('sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${routes.map(r => '  <url><loc>'+escape(url(r))+'</loc></url>').join('\n')}
</urlset>
`);

const out = 'site/public/';
rmSync('site/public',{recursive:true,force:true});
mkdirSync(out);
for (const g of routes.slice(1)) mkdirSync(out+g.slug);
for (const [path, content] of outputs) writeFileSync(out+path,content,{flag:'wx'});
for (const path of ['registry.json','LICENSE','assets/logo.svg','assets/idemify.mp4','site/social.png'])
  copyFileSync(path,out+path.split('/').at(-1));
