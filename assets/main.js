import { profileTranslations, renderProfileSections } from './profile-site.js?v=20261125-cv1';
import { loadResumeSnapshot } from './resume-data.js?v=20261125-cv1';
import { initResumeBuilder } from './resume-ui.js?v=20261125-cv1';
import { generateResumePdf } from './resume-pdf.js?v=20261125-cv1';
let websiteProfile = null;
const translations = {
  en: {
    skip:'Skip to content',navResearch:'Research',navPapers:'Papers',navExperience:'Experience',navContact:'Contact',navResume:'CV',resumeHeroLink:'Build a tailored CV ↗',resumeTitle:'CV studio',resumeSubtitle:'One profile. Two destinations.',resumeLoading:'Preparing the CV studio…',heroEyebrow:'COMBINATORICS & GRAPH THEORY',position:'PhD student · Tsinghua University',heroDescription:'My research interests are combinatorics and graph theory.',viewPapers:'Explore my papers',aboutTitle:'About',aboutFirst:'I am a PhD student in the Department of Mathematical Sciences at Tsinghua University, advised by Professor Mei Lu. Before joining Tsinghua, I studied at Nankai University.',aboutSecond:'My research centers on combinatorics and graph theory. I visited the Alfréd Rényi Institute of Mathematics in Budapest for one year with support from the China Scholarship Council, working with Ervin Győri and Dániel Gerbner.',researchTitle:'Research',researchSubtitle:'Questions, structures, and methods.',topicOne:'Extremal graph theory',topicOneText:'Generalized Turán problems, subgraph counts, asymptotic behavior of extremal numbers, and restrictions on paths and cycles.',topicTwo:'Hypergraphs & set systems',topicTwoText:'Berge hypergraphs, expansions, Brown–Erdős–Sós configurations, and extremal problems for set systems.',topicThree:'Entropy, coloring & the cluster method',topicThreeText:'Inducibility, list-color function thresholds, Turán-good properties, and cluster methods for chromatic polynomials.',papersTitle:'Papers',papersSubtitle:'Published work and preprints.',downloadBib:'Download bibliography',highlight:'RESEARCH HIGHLIGHT',featuredText:'A vertex-linear threshold for the Turán-good property, with an application to monotonicity of normalized chromatic polynomials.',filterAll:'All',filterPublished:'Published',filterPreprints:'Preprints',experienceTitle:'Experience',experienceSubtitle:'Education and research visits.',phdDate:'2023 — present',tsinghua:'Tsinghua University',phdDetail:'PhD student, Department of Mathematical Sciences',advisor:'Advisor: Professor Mei Lu',visitDate:'One-year research visit',visitDetail:'Budapest, Hungary · China Scholarship Council support',visitCollab:'Research with Ervin Győri and Dániel Gerbner',nankaiDate:'Before 2023',nankai:'Nankai University',nankaiDetail:'Undergraduate studies, mathematics',honorsTitle:'Honors',honorZhaoyi:'GigaDevice Scholarship, First Class',honorQin:'Qin Xiao Scholarship, First Class',honorWuhan:'Wuhan Yingcai Scholarship, First Class',contactTitle:'Contact',contactLead:'For research discussions and academic collaboration.',contactLocation:'Department of Mathematical Sciences, Tsinghua University\nBeijing 100084, China',lastUpdated:'Last updated · January 2027',backTop:'Back to top',abstract:'Overview',journal:'Journal',preprint:'Preprint',published:'Published',withdrawn:'Withdrawn',earlierPreprint:'Earlier combined preprint',copyBib:'Copy BibTeX',copied:'BibTeX copied',copyFallback:'Citation selected. Press Ctrl+C or ⌘C to copy.',paperCount:'papers',loadError:'The paper list could not load. Please use the bibliography or Google Scholar links above.'
  },
  zh: {
    skip:'跳到正文',navResearch:'研究方向',navPapers:'学术论文',navExperience:'学术经历',navContact:'联系',navResume:'生成简历',resumeHeroLink:'生成求职简历 ↗',resumeTitle:'简历工作室',resumeSubtitle:'一份资料，两种求职场景。',resumeLoading:'正在准备简历工作室…',heroEyebrow:'组合数学与图论',position:'清华大学数学系 · 博士研究生',heroDescription:'我的研究领域是组合数学与图论。',viewPapers:'查看学术论文',aboutTitle:'关于我',aboutFirst:'我是清华大学数学系博士研究生，导师为陆玫教授。本科就读于南开大学，研究方向为组合数学与图论。',aboutSecond:'我曾获国家留学基金委资助，赴匈牙利布达佩斯 Alfréd Rényi 数学研究所进行为期一年的交流，与 Ervin Győri 和 Dániel Gerbner 开展研究合作。',researchTitle:'研究方向',researchSubtitle:'关注的问题、结构与方法。',topicOne:'极值图论',topicOneText:'广义 Turán 问题、子图计数、极值数的渐近行为，以及禁用路、圈条件下的极值结构。',topicTwo:'超图与集合系统',topicTwoText:'Berge 超图、图的扩张、Brown–Erdős–Sós 构型，以及集合系统的极值问题。',topicThree:'熵方法、着色与 Cluster 方法',topicThreeText:'图的诱导密度、列表着色函数阈值、Turán-good 性质，以及色多项式的 Cluster 方法。',papersTitle:'学术论文',papersSubtitle:'已发表论文与预印本。',downloadBib:'下载 BibTeX 文献库',highlight:'近期研究',featuredText:'将 Turán-good 性质的充分条件推进到顶点数线性阈值，并将方法应用于归一化色多项式的单调性。',filterAll:'全部',filterPublished:'已发表',filterPreprints:'预印本',experienceTitle:'学术经历',experienceSubtitle:'教育背景与研究交流。',phdDate:'2023 — 至今',tsinghua:'清华大学',phdDetail:'数学系 · 博士研究生',advisor:'导师：陆玫教授',visitDate:'为期一年的研究交流',visitDetail:'匈牙利布达佩斯 · 国家留学基金委资助',visitCollab:'与 Ervin Győri、Dániel Gerbner 开展研究合作',nankaiDate:'2023 年之前',nankai:'南开大学',nankaiDetail:'数学专业 · 本科学习',honorsTitle:'荣誉奖励',honorZhaoyi:'兆易奖学金 · 一等',honorQin:'秦晓奖学金 · 一等',honorWuhan:'武汉英才奖学金 · 一等',contactTitle:'联系',contactLead:'欢迎就相关研究问题进行学术交流与合作。',contactLocation:'清华大学数学系\n中国北京，100084',lastUpdated:'最近更新 · 2027 年 1 月',backTop:'回到顶部',abstract:'研究概述',journal:'期刊原文',preprint:'预印本',published:'已发表',withdrawn:'已撤回',earlierPreprint:'早期合并稿',copyBib:'复制 BibTeX',copied:'已复制 BibTeX 引用',copyFallback:'引用已选中，请按 Ctrl+C 或 ⌘C 复制。',paperCount:'篇论文',loadError:'论文列表暂时无法加载，可使用上方文献库或 Google Scholar 查看。'
  }
};
let language = 'en';
let papers = [];
let activeFilter = 'all';
try { if(localStorage.getItem('xz-language') === 'zh') language = 'zh'; } catch {}
function applyLanguage(){
  document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en';
  const liveCopy = profileTranslations(websiteProfile, language);
  document.querySelectorAll('[data-i18n]').forEach(el => { const value = liveCopy[el.dataset.i18n] || translations[language][el.dataset.i18n]; if(value) { el.textContent = value; if(el.dataset.i18n === 'contactLocation') el.style.whiteSpace = 'pre-line'; } });
  const button = document.getElementById('language-toggle');
  button.textContent = language === 'en' ? '中文' : 'English';
  button.setAttribute('aria-label',language === 'en' ? '切换为中文' : 'Switch to English');
  document.title = language === 'en' ? 'Xiamiao Zhao · Combinatorics & Graph Theory' : '赵夏淼 · 组合数学与图论';
  if(papers.length) renderPapers();
  renderProfileSections(websiteProfile, language);
  document.dispatchEvent(new CustomEvent('xz:languagechange', {detail:{language}}));
}
document.getElementById('language-toggle').addEventListener('click',() => {language = language === 'en' ? 'zh' : 'en';try{localStorage.setItem('xz-language',language)}catch{}applyLanguage()});
applyLanguage();
function escapeHTML(value){return String(value).replace(/[&<>"']/g,c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function paperArchiveLinks(p){
  const links = [];
  if(p.arxiv){
    links.push(`<a class="paper-link" href="https://arxiv.org/abs/${escapeHTML(p.arxiv)}" target="_blank" rel="noopener noreferrer">arXiv</a>`);
    if(!p.withdrawn)links.push(`<a class="paper-link" href="https://arxiv.org/pdf/${escapeHTML(p.arxiv)}" target="_blank" rel="noopener noreferrer">PDF</a>`);
  }
  if(p.preprintUrl)links.push(`<a class="paper-link" href="${escapeHTML(p.preprintUrl)}" target="_blank" rel="noopener noreferrer">${escapeHTML(p.preprintLabel || translations[language].preprint)}</a>`);
  if(p.relatedPreprint?.url)links.push(`<a class="paper-link" href="${escapeHTML(p.relatedPreprint.url)}" target="_blank" rel="noopener noreferrer">${translations[language].earlierPreprint}</a>`);
  return links.join('');
}
function renderPapers(){
  const selected = papers.filter(p => activeFilter === 'all' || p.status === activeFilter);
  document.getElementById('paper-count').textContent = `${selected.length} ${translations[language].paperCount}`;
  document.getElementById('publication-list').innerHTML = selected.map(p => `<article class="paper"><span class="paper-year">${escapeHTML(p.year || '—')}</span><div><h3>${escapeHTML(p.title)}</h3><p class="authors">${p.authors.map(a => a === 'Xiamiao Zhao' ? `<strong>${a}</strong>` : escapeHTML(a)).join(', ')}</p><p class="venue">${escapeHTML(language === 'zh' ? (p.venueZh || p.venue) : p.venue)}</p><div class="paper-actions"><span class="status-tag">${translations[language][p.withdrawn ? 'withdrawn' : p.status]}</span>${p.journal ? `<a class="paper-link" href="${escapeHTML(p.journal)}" target="_blank" rel="noopener noreferrer">${translations[language].journal}</a>` : ''}${paperArchiveLinks(p)}${!p.arxiv && p.pdf ? `<a class="paper-link" href="${escapeHTML(p.pdf)}" target="_blank" rel="noopener noreferrer">PDF</a>` : ''}${p.scholar ? `<a class="paper-link" href="${escapeHTML(p.scholar)}" target="_blank" rel="noopener noreferrer">Scholar</a>` : ''}<button type="button" class="cite-button" data-cite="${escapeHTML(p.id)}" aria-label="${translations[language].copyBib}: ${escapeHTML(p.title)}">${translations[language].copyBib}</button></div><details><summary>${translations[language].abstract}</summary><p>${escapeHTML(p.overview[language])}</p></details></div></article>`).join('');
}
document.querySelectorAll('[data-filter]').forEach(button => button.addEventListener('click',() => {activeFilter = button.dataset.filter;document.querySelectorAll('[data-filter]').forEach(b => {const active = b === button;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active))});if(papers.length)renderPapers()}));
let toastTimer;
function toast(message){const el = document.getElementById('toast');el.textContent = message;el.classList.add('visible');clearTimeout(toastTimer);toastTimer = setTimeout(() => el.classList.remove('visible'),3000)}
document.getElementById('publication-list').addEventListener('click',async event => {const button = event.target.closest('[data-cite]');if(!button)return;const paper = papers.find(p => p.id === button.dataset.cite);if(!paper)return;try{await navigator.clipboard.writeText(paper.bibtex);toast(translations[language].copied)}catch{const area = document.createElement('textarea');area.value = paper.bibtex;area.setAttribute('aria-label','BibTeX citation');area.style.cssText = 'position:fixed;left:5%;top:30%;width:90%;height:240px;z-index:50;background:white;color:#182c49;padding:20px;';document.body.append(area);area.focus();area.select();toast(translations[language].copyFallback);area.addEventListener('blur',() => area.remove(),{once:true})}});
fetch(new URL('publications.json?v=20270101-1',import.meta.url)).then(r => {if(!r.ok)throw new Error('Paper data unavailable');return r.json()}).then(data => {papers = data;renderPapers()}).catch(() => {document.getElementById('paper-count').textContent = translations[language].loadError});


fetch(new URL('profile.json', import.meta.url), {cache:'no-store'}).then(response => {if(!response.ok)throw new Error('Profile unavailable');return response.json()}).then(profile => {websiteProfile=profile;applyLanguage()}).catch(() => {});
initResumeBuilder({loadSnapshot:loadResumeSnapshot,generatePdf:generateResumePdf});

