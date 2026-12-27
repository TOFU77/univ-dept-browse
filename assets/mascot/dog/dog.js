// 犬のマスコットを <robo-dog> という部品として使う。ほかに必要なファイルは、同じ場所の dog.webp と dog.json だけ
//   <script type="module" src="https://tofu77.github.io/univ-dept-browse/assets/mascot/dog/dog.js"></script>
//   <robo-dog anim="idle" size="120"></robo-dog>
// 属性: anim=動きの名前（dog.json の anims）、size=表示の大きさ（px）、flip=左右を反転、still=触っても反応しない
// JavaScript から: el.play('joy')（1回だけの動きは、終わると anim に戻る。終わると解決する Promise を返す）
const at=f=>new URL(f,import.meta.url).href;
export const data=fetch(at('dog.json')).then(r=>{if(!r.ok)throw new Error('dog.json '+r.status);return r.json()});
export const sheet=at('dog.webp');
const calm=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;
const HEART='<svg viewBox="0 0 9 8" shape-rendering="crispEdges"><path fill="#252945" d="M1 0h3v1h1V0h3v1h1v3H8v1H7v1H6v1H5v1H4V7H3V6H2V5H1V4H0V1h1z"/><path fill="#e06767" d="M1 1h3v1h1V1h3v3H7v1H6v1H5v1H4V6H3V5H2V4H1z"/></svg>';

export class RoboDog extends HTMLElement{
  static observedAttributes=['anim','size','flip','still'];
  #body;#timer=0;#run=0;#d=null;#done=null;
  constructor(){
    super();const r=this.attachShadow({mode:'open'});
    r.innerHTML=`<style>:host{display:inline-block;position:relative;width:var(--s,96px);height:var(--s,96px);touch-action:manipulation}:host([hidden]){display:none}
#b{width:100%;height:100%;background:url("${sheet}") 0 0/800% 400% no-repeat}:host(:not([still])){cursor:pointer}
i{position:absolute;top:8%;width:18%;pointer-events:none;animation:up 1.1s ease-out both}@keyframes up{0%{opacity:0;transform:translateY(40%)}20%{opacity:1}100%{opacity:0;transform:translateY(-190%)}}
@keyframes hop{0%,50%,100%{transform:none}25%,75%{transform:translateY(-26%)}}.hop{animation:hop 1.05s ease-in-out}svg{display:block;width:100%}</style><div id="b" part="body"></div>`;
    this.#body=r.getElementById('b');this.addEventListener('click',()=>{if(!this.hasAttribute('still'))this.play('joy')});
  }
  connectedCallback(){if(!this.hasAttribute('role')){this.setAttribute('role','img');this.setAttribute('aria-label','ロボット犬のマスコット')}
    this.#size();data.then(d=>{this.#d=d;if(this.isConnected)this.#start(this.#base())}).catch(e=>console.error('robo-dog',e))}
  disconnectedCallback(){this.#stop()}
  attributeChangedCallback(n){if(n==='size')this.#size();else if(this.#d&&this.isConnected&&n!=='still')this.#start(this.#base())}
  #size(){this.style.setProperty('--s',(+this.getAttribute('size')||96)+'px')}
  #base(){const a=this.getAttribute('anim');return this.#d.anims[a]?a:'idle'}
  #stop(){clearTimeout(this.#timer);this.#run++;this.#done?.();this.#done=null}
  #show([f,,m]){this.#body.style.backgroundPosition=`${f%8/7*100}% ${(f/8|0)/3*100}%`;this.#body.style.scale=(!!m!==this.hasAttribute('flip'))?'-1 1':''}
  #start(name,end){this.#stop();const a=this.#d.anims[name],run=this.#run;let i=0;
    const go=()=>{if(run!==this.#run)return;if(i===a.steps.length){if(!a.loop){end?.();return}i=0}const s=a.steps[i++];this.#show(s);if(calm()&&a.loop)return;if(a.steps.length>1||!a.loop)this.#timer=setTimeout(go,s[1])};go()}
  async play(name){const d=await data;if(!d.anims[name])throw new Error('動きがない: '+name);this.#d=d;if(!this.isConnected)return;
    return new Promise(ok=>{this.#start(name,()=>{ok();this.#done=null;this.#start(this.#base())});this.#done=ok;
      if(name==='joy'){const b=this.#body;if(!calm()){b.classList.remove('hop');void b.offsetWidth;b.classList.add('hop')}
        this.shadowRoot.querySelectorAll('i').forEach(e=>e.remove());[12,42,70].forEach((x,k)=>{const h=document.createElement('i');h.innerHTML=HEART;h.style.left=x+'%';h.style.animationDelay=k*.14+'s';h.onanimationend=()=>h.remove();this.shadowRoot.append(h)})}})}
}
if(!customElements.get('robo-dog'))customElements.define('robo-dog',RoboDog);
