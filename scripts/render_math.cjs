// Build-time local TeX renderer. No runtime library is embedded or fetched.
const fs=require('fs');
const path=require('path');
const root=path.join(path.dirname(require.resolve('mathjax-full/package.json')),'js');
const {mathjax}=require(path.join(root,'mathjax.js'));
const {TeX}=require(path.join(root,'input/tex.js'));
const {SVG}=require(path.join(root,'output/svg.js'));
const {liteAdaptor}=require(path.join(root,'adaptors/liteAdaptor.js'));
const {RegisterHTMLHandler}=require(path.join(root,'handlers/html.js'));
const {AllPackages}=require(path.join(root,'input/tex/AllPackages.js'));
const adaptor=liteAdaptor(); RegisterHTMLHandler(adaptor);
const doc=mathjax.document('',{InputJax:new TeX({packages:AllPackages.filter(p=>!['autoload','require','html'].includes(p))}),OutputJax:new SVG({fontCache:'local'})});
const items=JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(items.map(m=>{try{let svg=adaptor.outerHTML(doc.convert(m.tex,{display:m.display}));if(svg.includes('data-mml-node="merror"'))return {error:'MathJax parse error'};return {svg};}catch(e){return {error:String(e)};}})));
