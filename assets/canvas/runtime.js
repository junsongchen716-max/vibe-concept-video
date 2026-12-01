(function(G){'use strict';
const cv=document.getElementById('stage'),c=cv.getContext('2d',{willReadFrequently:true});
G.END=PLAN.segments.at(-1).end;G.FPS=PLAN.fps||30;G.META={title:PLAN.title};
const words=(lines,u,d)=>{const opacity=A.p(u,0,.4)*(1-A.p(u,d-.35,d));A.layer(c,opacity,()=>lines.forEach((s,i)=>{const base=i?34:86,weight=i?470:590;c.font=weight+' '+base+'px F';let size=Math.min(base,base*1640/Math.max(1,c.measureText(s).width));if(size<24)throw new Error('主体字过长，请拆镜或改写');A.text(c,s,960,420+i*106,size,i?A.C.white:A.C.gold,'center',weight)}))};
G.seek=t=>{t=Math.max(0,Math.min(END-1/FPS,t));c.reset();A.background(c,t);const s=PLAN.segments.find(s=>t>=s.start&&t<s.end);if(!s)return;const u=t-s.start,d=s.end-s.start;
 if(s.kind==='card'||s.kind==='credits'){words(s.text||[s.caption||PLAN.title],u,d);return}
 if(!G.SCENES||!Object.hasOwn(SCENES,s.id)||typeof SCENES[s.id]!=='function')throw new Error('尚未实现原创场景：'+s.id);
 A.layer(c,A.p(u,0,.25),()=>R.scene(c,0,u,t,()=>SCENES[s.id](c,u,t,s)));
 if(s.caption){let a=s.caption_start??.25,b=s.caption_end??(d-1);if(b<=a)throw new Error('字幕没有可读时段：'+s.id);
  if(u>=a&&u<=b)A.caption(c,s.caption,A.p(u,a,a+.18)*(1-A.p(u,b-.18,b)))}
};
Promise.all([document.fonts.load('470 46px F'),document.fonts.load('590 110px F')]).then(()=>{
 for(const s of PLAN.segments){if((s.kind==='card'||s.kind==='credits')&&s.text.length>4)throw new Error('主体字行数过多，请拆镜');if(s.kind==='scene'&&(!G.SCENES||!Object.hasOwn(SCENES,s.id)||typeof SCENES[s.id]!=='function'))throw new Error('请先按分镜绘制：'+s.id);if(s.kind==='scene'&&s.caption){c.font='470 46px F';if(c.measureText(s.caption).width>1760)throw new Error('字幕过长，需要改写：'+s.id)}}
 seek(0);G.READY=true
}).catch(e=>{G.STARTUP_ERROR=String(e);console.error(e)});
})(window);
