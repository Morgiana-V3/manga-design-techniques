// 双页分镜的原图为等宽的 A、B 两版，每版正中是装订线。
// 复用原始图像的像素坐标。切换单页和灰带时只改变可视范围。
const makeElement=(tag,cls='',label='')=>{
  const el=document.createElement(tag)
  if(cls)el.className=cls
  if(label)el.textContent=label
  return el
}
function choices(title,names,onSelect){
  const box=makeElement('div','choices')
  box.setAttribute('role','group')
  box.setAttribute('aria-label',title)
  names.forEach((name,i)=>{
    const btn=makeElement('button','',name)
    btn.type='button'
    btn.setAttribute('aria-pressed',String(i===0))
    btn.onclick=()=>{
      Array.from(box.children).forEach((item,j)=>item.setAttribute('aria-pressed',String(i===j)))
      onSelect(i)
    }
    box.append(btn)
  })
  return box
}
const narrowProof=matchMedia('(max-width: 650px)')
const wideProof=matchMedia('(min-width: 921px)')
function setupSpread(f){
  const s=f.closest('section'), a=one('.view',f), orig=one('.sheet img',a)
  const width=Number(orig.getAttribute('width'))/2, height=Number(orig.getAttribute('height'))
  const bar=one('.bar',f), tools=makeElement('div','proof-tools')
  const area=makeElement('span','proof-desk')
  const trialTitle=()=>document.body.classList.contains('trial-on')?s.dataset.story:one('.regular',s).textContent
  let version=0, side=0, cover=0
  const sideLabel=['摊开','右页','左页']
  const pages=choices(s.dataset.story+'显示范围',sideLabel,i=>{
    side=i
    draw()
  })
  pages.classList.add('page-choices')
  const binder=makeElement('div','binder')
  const input=makeElement('input')
  input.type='range';input.min='0';input.max='10';input.step='0.5';input.value='0'
  input.id='mask-'+s.id
  input.setAttribute('aria-label','遮挡宽度，占展开全宽的百分比，仅作模拟')
  const value=makeElement('output','proof-value','0%')
  value.setAttribute('for',input.id)
  const mask=makeElement('button','mask','模拟中缝')
  mask.type='button';mask.setAttribute('aria-pressed','false')
  mask.title='遮住展开宽度的一部分，仅供试读。再点一次还原'
  function showCover(number){
    cover=number
    mask.setAttribute('aria-pressed',String(cover>0))
    input.value=String(cover);value.value=cover+'%'
    input.setAttribute('aria-valuetext','占整幅宽度的 '+cover+'%')
    area.style.setProperty('--strip',cover+'%')
  }
  mask.onclick=()=>showCover(cover?0:5)
  input.oninput=()=>showCover(Number(input.value))
  binder.append(mask,input,value)
  tools.append(pages,binder)
  f.insertBefore(tools,a)
  if(s.id==='spread-binding'){
    const note=makeElement('small','mask-note','试遮宽度按整幅计算，只模拟遮挡。印刷尺寸以承印方模板为准。')
    tools.after(note)
  }
  a.append(area)
  a.classList.add('has-proof')
  const save=makeElement('a','save-sheet','保存对比图')
  save.href=orig.src
  save.download=s.dataset.story+'-对比页.png'
  bar.append(save)
  ;[0,1].forEach(i=>{
    const holder=makeElement('span','proof-window')
    const copy=orig.cloneNode(false)
    copy.alt=''
    copy.removeAttribute('width');copy.removeAttribute('height')
    const blind=makeElement('span','proof-blind')
    holder.setAttribute('data-version','AB'[i])
    holder.setAttribute('aria-hidden','true')
    holder.append(copy,blind)
    area.append(holder)
  })
  function geometry(part,stacked){
    const w=side?width/2:width, count=part?1:2
    return {w:w*(stacked?1:count), h:height*(stacked?count:1)}
  }
  function paint(desk,part,stacked){
    desk.dataset.side=String(side)
    desk.classList.toggle('stack',stacked)
    desk.style.setProperty('--strip',cover+'%')
    const g=geometry(part,stacked)
    desk.style.aspectRatio=g.w+' / '+g.h
    Array.from(desk.children).forEach((holder,i)=>{
      holder.hidden=Boolean(part&&i!==part-1)
      const image=holder.firstElementChild
      image.style.width=side?'400%':'200%'
      image.style.transform='translateX(-'+(i*50+(side===1?25:0))+'%)'
    })
    return g
  }
  const nameOf=part=>(part?'AB'[part-1]+' 版':'A、B 对照')+' · '+sideLabel[side]
  function draw(){
    const g=paint(area,version,!version&&!side&&narrowProof.matches)
    const available=wideProof.matches?'clamp(380px, 100svh - 290px, 770px)':'clamp(380px, 100svh - 312px, 740px)'
    a.style.setProperty('--limit','min(100%, calc('+available+' * '+g.w/g.h+'))')
    if(narrowProof.matches&&!side)a.style.setProperty('--limit','100%')
    a.setAttribute('aria-label','放大'+s.dataset.story+'，'+nameOf(version))
    schedule()
  }
  f.proof={
    select(part){version=part;draw()},
    enlarged(part){
      let desk=one('.proof-desk',tile)
      if(!desk){
        desk=area.cloneNode(true)
        tile.append(desk)
      }
      tile.classList.add('proof-zoom')
      const g=paint(desk,part,!part&&!side&&narrowProof.matches)
      const scale=zoom.classList.contains('actual')?1:Math.min((zoom.clientWidth-22)/g.w,(zoom.clientHeight-22)/g.h,1)
      tile.style.cssText='position:relative;flex:none;margin:auto;width:'+g.w*scale+'px;height:'+g.h*scale+'px'
      one('dialog strong').textContent=trialTitle()+' · '+sideLabel[side]+(cover?' · 遮挡 '+cover+'%':'')
      Array.from(opts.children).forEach((el,i)=>el.setAttribute('aria-pressed',String(i===part)))
    }
  }
  narrowProof.addEventListener('change',draw)
  wideProof.addEventListener('change',draw)
  showCover(0);draw()
}
all('.spread figure').forEach(setupSpread)
dialog.addEventListener('close',()=>{
  tile.classList.remove('proof-zoom')
  one('.proof-desk',tile)?.remove()
})
