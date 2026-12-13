
// 整页保持原图。逐格时按制作用坐标加可移除的遮片，纸张版始终印两幅全图。
;(()=>{
  const make=(tag,cls,label)=>{
    const e=document.createElement(tag)
    if(cls)e.className=cls
    if(label)e.textContent=label
    return e
  }
  function button(box,name,label,run){
    const b=make('button',name,label)
    b.type='button'
    b.onclick=run
    box.append(b)
    return b
  }
  all('section.scripted').forEach(s=>{
    const f=one('figure',s),source=one('.manuscript',s),bar=one('.bar',f)
    const view=one('.view',f),sheet=one('.sheet',f),img=one('img',sheet)
    const frames=JSON.parse(s.dataset.frames),W=Number(img.getAttribute('width'))/2,H=Number(img.getAttribute('height'))
    const grid=make('div','cut-tools'),controls=make('div','cut-steps')
    controls.setAttribute('role','group')
    controls.setAttribute('aria-label','按漫画阅读顺序操作')
    const counts=make('span','cut-count'),masks=make('span','cut-masks')
    masks.setAttribute('aria-hidden','true')
    counts.setAttribute('aria-live','polite')
    const fold=make('details','try-source')
    fold.append(make('summary','','核对原剧本'),source.cloneNode(true),make('p','try-question',s.dataset.question))
    const tip=make('span','cut-helper','选 A 或 B。开启逐格看后，点画面读下一格。')
    grid.append(controls,tip)
    sheet.append(masks)
    f.append(grid,fold)
    let v=0,mode='',at=0
    const parts=()=>frames[v-1]||[]
    const allVisible=()=>!mode || (mode==='step' && at===parts().length-1)
    const download=make('a','save-sheet','存图')
    download.href=img.src
    if(img.src.startsWith('data:')||(/^https?:$/.test(location.protocol)&&download.origin===location.origin)){
      download.download=s.dataset.story+'-对比.png'
      download.title='保存完整 A、B 对比图'
    }else{
      download.target='_blank'
      download.rel='noopener noreferrer'
      download.textContent='原图'
      download.title='新标签页打开完整对比图，可另存或长按保存'
    }
    bar.insertBefore(download,one('.enlarge',f))
    const walk=button(controls,'step-mode','逐格看',()=>start('step'))
    const hide=button(controls,'omit-mode','遮一格',()=>start('mask'))
    const prev=button(controls,'cut-prev','上一格',()=>move(-1))
    controls.append(counts)
    const next=button(controls,'cut-next','下一格',()=>move(1))
    const selector=make('div','omit-pick')
    controls.append(selector)
    const complete=button(controls,'cut-all','看整页',()=>{clear();walk.focus({preventScroll:true});fit()})
    // 嵌入特写被遮住时，用 A 版同一位置的底图还原远景。反过来遮住远景时，仍保留特写。
    const contains=([x,y,w,h],[u,t,a,b])=>u>=x&&t>=y&&u+a<=x+w&&t+b<=y+h
    function layer(rect,from,cls){
      const [x,y,w,h]=rect
      const el=make('span','cut-cover '+cls)
      el.style.cssText='left:'+100*x/W+'%;top:'+100*y/H+'%;width:'+100*w/W+'%;height:'+100*h/H+'%'
      if(from){
        const pic=img.cloneNode(false)
        pic.alt=''
        pic.style.cssText='width:'+200*W/w+'%;max-width:none;height:auto;transform:none;left:'+(-100*(x+(from-1)*W)/w)+'%;top:'+(-100*y/h)+'%;'
        el.append(pic)
      }else if(mode==='mask'){
        el.append(make('span','omitted','第 '+(at+1)+' 格已遮住'))
      }
      masks.append(el)
    }
    function draw(){
      const active=Boolean(mode),list=parts(),single=mode==='mask'
      f.classList.toggle('drill',active)
      f.classList.toggle('uncovering',mode==='step')
      s.classList.toggle('testing',active)
      walk.hidden=hide.hidden=active
      tip.hidden=active
      complete.hidden=!active
      counts.hidden=prev.hidden=next.hidden=mode!=='step'
      selector.hidden=!single
      masks.replaceChildren()
      one('.enlarge',f).hidden=!allVisible()
      download.hidden=active
      view.title=mode==='step'?'点击画面看下一格':single?'点击画面恢复整页':'放大对比图'
      view.setAttribute('aria-label',view.title)
      if(!active){schedule();return}
      if(single){
        all('button',selector).forEach((b,i)=>b.setAttribute('aria-pressed',String(i===at)))
      }else{
        counts.textContent='第 '+(at+1)+' / '+list.length+' 格'
        prev.disabled=at===0
        next.textContent=allVisible()?'从头看':'下一格'
        if(allVisible()){view.title='点击画面从头看';view.setAttribute('aria-label',view.title)}
      }
      const hidden=i=>single?i===at:i>at
      list.forEach((r,i)=>{
        const parent=list.findIndex((q,j)=>j<i&&contains(q,r))
        if(parent!==-1&&hidden(parent)){
          if(!hidden(i))layer(r,v,'retained')
        }else if(hidden(i)){
          layer(r,0,'missing')
        }
      })
      schedule()
    }
    function fit(){
      const r=f.getBoundingClientRect(),top=one('.mast').offsetHeight
      if(r.top<top-2||r.bottom>innerHeight+1)f.scrollIntoView({block:'start'})
      schedule()
    }
    function move(n){
      if(mode!=='step')return
      at=Math.max(0,(at+n)%parts().length)
      draw()
    }
    function clear(){
      mode=''
      at=0
      fold.open=false
      selector.replaceChildren()
      draw()
    }
    function start(task){
      if(!v)chooseVersion.get(f)(task==='step'?1:2)
      mode=task;at=0
      selector.replaceChildren()
      if(task==='mask'){
        selector.append(make('span','','遮住'))
        parts().forEach((_,i)=>{
          const b=button(selector,'omit-number',String(i+1),()=>{at=i;draw()})
          b.setAttribute('aria-label','遮住第 '+(i+1)+' 格')
        })
      }
      draw()
      ;(task==='step'?next:one('button',selector)).focus({preventScroll:true})
      fit()
    }
    f.sequence={reset:part=>{
      v=part
      if(mode&&v)start(mode)
      else clear()
    }}
    one('.trial')?.addEventListener('click',clear,{capture:true})
    view.addEventListener('click',e=>{
      if(!mode||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return
      e.stopImmediatePropagation();e.preventDefault()
      if(mode==='step')move(1)
      else{clear();fit()}
    },true)
    f.addEventListener('keydown',e=>{
      if(!mode||e.altKey||e.ctrlKey||e.metaKey)return
      if(e.key==='Escape'){e.preventDefault();complete.click()}
      if(mode==='step'&&['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();move(e.key==='ArrowDown'?1:-1)}
    })
    f.sequence.reset(Number(one('.modes button[aria-pressed=true]',f).dataset.part))
  })
})()
