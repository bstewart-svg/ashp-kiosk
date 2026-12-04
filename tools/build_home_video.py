#!/usr/bin/env python3
"""Build home-video/ (Home slides with the Central Fill Video) from home/index.html.

Slides 1 to 4 of the Home deck, then the line film (Overview plus the 13 stations, the same clips as central-fill/, then
the closing drone shot and end card), then slides 5 to 9. The film plays once per pass through the deck. Captions of the
voice-over (home-video/captions.js) show over the film; a CC button at the lower right turns them on and off.
Media are shared, not copied: slides use ../home/media/, the film uses ../central-fill/video/. Re-run after a Home deck
rebuild:  python3 tools/build_home_video.py
"""
import hashlib, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = open(os.path.join(ROOT, "home/index.html")).read()

# 1. point the slides at the Home deck's media
src = src.replace('src="media/', 'src="../home/media/').replace("url('media/", "url('../home/media/").replace('"./media/', '"../home/media/')
src = src.replace("<title>Home</title>", "<title>Home + Central Fill Video</title>")

# 2. insert the film after slide 4
VIDEO_SLIDE = '''<section class="slide vid" data-video="1" style="background:#101e33" aria-label="Central Fill Video">
  <video id="va" muted playsinline preload="auto" disablepictureinpicture></video>
  <video id="vb" muted playsinline preload="auto" disablepictureinpicture></video>
  <div id="scrim"></div>
  <nav id="chapters" aria-label="Stations"></nav>
  <div id="cap" aria-live="off"><span></span></div>
</section>
'''
m = list(re.finditer(r'<section class="slide"', src))
assert len(m) == 9, len(m)
src = src[:m[4].start()] + VIDEO_SLIDE + src[m[4].start():]

# 3. styles: film, station strip (as central-fill/), captions, CC button
CSS = '''
/* Central Fill Video slide */
.slide.vid{contain:strict}
.slide.vid video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;background:#101e33;z-index:1}
.slide.vid video.front{z-index:2}
#scrim{position:absolute;left:0;right:0;top:0;height:220px;z-index:3;pointer-events:none;
  background:linear-gradient(180deg,rgba(5,8,13,.72) 0%,rgba(5,8,13,.42) 55%,rgba(5,8,13,0) 100%);transition:opacity .6s}
#chapters{position:absolute;left:56px;right:56px;top:0;z-index:4;display:flex;justify-content:space-between;column-gap:14px;transition:opacity .6s}
#chapters button{all:unset;display:block;flex:0 0 auto;padding:38px 0 34px;cursor:pointer;color:rgba(255,255,255,.62);
  font:500 13px/1.35 'IBM Plex Mono',monospace;letter-spacing:.07em;text-transform:uppercase;white-space:nowrap;transition:color .4s}
#chapters button .t{display:block;height:3px;border-radius:2px;background:rgba(255,255,255,.26);margin-bottom:14px;overflow:hidden}
#chapters button .t b{display:block;height:100%;width:0;background:#ffd255}
#chapters button .n{display:block;font-weight:600;margin-bottom:2px}
#chapters button.on{color:#fff}
#chapters button.on .n{color:#ffd255}
#chapters button.done .t b{width:100%;background:rgba(255,255,255,.5)}
.slide.vid.closing #chapters,.slide.vid.closing #scrim{opacity:0;pointer-events:none}
/* Captions: two lines at most, above the controls */
#cap{position:absolute;left:220px;right:220px;bottom:128px;z-index:5;text-align:center;pointer-events:none;transition:opacity .25s}
#cap span{display:inline;padding:.12em .5em;line-height:1.55;font:500 40px/1.5 'Funnel Sans',sans-serif;color:#fff;
  background:rgba(5,8,13,.74);border-radius:8px;-webkit-box-decoration-break:clone;box-decoration-break:clone;opacity:0;transition:opacity .2s}
#cap span.on{opacity:1}
body.nocc #cap{opacity:0}
/* CC toggle, lower right, only on the film */
#cc{position:fixed;right:max(18px,env(safe-area-inset-right));bottom:max(14px,env(safe-area-inset-bottom));z-index:10;
  appearance:none;border:1px solid rgba(255,255,255,.22);border-radius:12px;min-width:76px;height:64px;padding:0 14px;
  display:none;align-items:center;justify-content:center;gap:8px;cursor:pointer;color:#fff;
  font:600 20px/1 'IBM Plex Mono',monospace;letter-spacing:.06em;background:rgba(8,14,24,.55);
  backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
#cc i{display:block;width:10px;height:10px;border-radius:50%;background:#ffd255;transition:background .3s}
body.nocc #cc i{background:rgba(255,255,255,.3)}
body.nocc #cc{color:rgba(255,255,255,.7)}
body.onvid #cc{display:flex}
#cc:active{background:rgba(255,255,255,.18)}
'''
src = src.replace("</style>", CSS + "</style>", 1)
src = src.replace('<div id="cache"></div>', '<button id="cc" aria-pressed="true" aria-label="Captions"><i></i>CC</button>\n<div id="cache"></div>', 1)

# 4. assets: the film, the closing and the captions join the offline list
CH = [f"../central-fill/video/ch-{i:02d}.mp4" for i in range(14)] + [f"../central-fill/video/poster-{i:02d}.jpg" for i in range(14)]
extra = CH + ["./video/closing.mp4", "./video/poster-closing.jpg", "./captions.js", "../fonts/IBMPlexMono-500.woff2", "../fonts/IBMPlexMono-600.woff2"]
src = src.replace('var ASSETS=["./", "./index.html", ', 'var ASSETS=["./", "./index.html", ' + ", ".join(f'"{u}"' for u in extra) + ", ", 1)
src = src.replace("<script>var ASSETS=", '<script src="captions.js"></script>\n<script>var ASSETS=', 1)

# 5. player: the film is one stop in the deck
P = src[src.index("<script>\n(function(){"):]
rep = [
 ("  playBtn.addEventListener('click',function(e){ e.stopPropagation(); wake(); if(!playing) show(cur+1); setPlaying(!playing); });",
  "  playBtn.addEventListener('click',function(e){ e.stopPropagation(); wake();\n    if(isVid(cur)){ if(playing){ film.pause(); setPlaying(false); } else setPlaying(true); return; }\n    if(!playing) show(cur+1); setPlaying(!playing); });"),
 # schedule: no timer on the film; the film ends the stop itself
 ("""    dwell=+slides[cur].dataset.adv||7000; t0=Date.now();""",
  """    if(isVid(cur)){ film.play(); return; }
    dwell=+slides[cur].dataset.adv||7000; t0=Date.now();"""),
 ("""  function show(n){
    n=(n+N)%N; if(n===cur) return;
    var prev=slides[cur]; cur=n; var el=slides[n];""",
  """  function isVid(n){ return n>=0 && slides[n] && slides[n].dataset.video==='1'; }
  function show(n){
    n=(n+N)%N; if(n===cur) return;
    if(isVid(cur)) film.stop();
    var prev=slides[cur]; cur=n; var el=slides[n];
    document.body.classList.toggle('onvid',isVid(n));
    if(isVid(n)) film.start();"""),
 ("""    playing=p; playBtn.innerHTML=p?PAUSE:PLAY; playBtn.setAttribute('aria-label',p?'Pause':'Play');""",
  """    playing=p; playBtn.innerHTML=p?PAUSE:PLAY; playBtn.setAttribute('aria-label',p?'Pause':'Play');
    if(isVid(cur) && p){ if(film.finished) show(cur+1); else film.play(); }"""),
 # tap to navigate does nothing on the film (visitors tap stations there); swipes still work
 ("""    if(e.target.closest && e.target.closest('#ctl')) return;""",
  """    if(e.target.closest && e.target.closest('#ctl,#cc,#chapters')) return;"""),
 ("""    if(Math.abs(dx)<20 && Math.abs(dy)<20 && Date.now()-st<600){ manual""",
  """    if(Math.abs(dx)<20 && Math.abs(dy)<20 && Date.now()-st<600 && !isVid(cur)){ manual"""),
]
for a, b in rep:
    assert a in P, a[:60]
    P = P.replace(a, b, 1)

FILM = r'''
  // ---- Central Fill Video: Overview + 13 stations (central-fill/ clips), then the closing. Plays once per pass.
  var film=(function(){
    var NAMES=['Overview','Vial Feeder','Conveyance','HV Wall','MV Automation','Manual Fill','Imaging',
      'Verification','Exception','Cap and Seal','Unit-of-Use','Collation','Packaging','Sortation'];
    // film seconds where each clip starts (v33 line demo); captions are in film seconds
    var START=[0,24.72,39.02,51.50,72.91,92.41,124.49,132.71,148.75,156.35,171.33,191.31,211.81,239.26,249.40], TOTAL=262.40;
    var slide=document.querySelector('.slide.vid'), nav=document.getElementById('chapters'), btns=[];
    var capEl=document.querySelector('#cap span'), capIdx=-1;
    function pad(i){ return (i<10?'0':'')+i; }
    function src(i){ return i<14 ? '../central-fill/video/ch-'+pad(i)+'.mp4' : 'video/closing.mp4'; }
    function poster(i){ return i<14 ? '../central-fill/video/poster-'+pad(i)+'.jpg' : 'video/poster-closing.jpg'; }
    NAMES.forEach(function(name,i){
      var b=document.createElement('button');
      b.innerHTML='<span class="t"><b></b></span><span class="n">'+pad(i)+'</span><span class="l"></span>';
      b.querySelector('.l').textContent=name;
      b.addEventListener('click',function(e){ e.stopPropagation(); wake(); go(i); });
      nav.appendChild(b); btns.push(b);
    });
    var front=document.getElementById('va'), back=document.getElementById('vb'), ch=0, active=false, api={finished:false};
    function load(v,i){ v.dataset.ch=i; v.poster=poster(i); v.src=src(i); v.load(); }
    function playSafe(v){ var p=v.play(); if(p&&p.catch) p.catch(function(){}); }
    function swap(){ var t=front; front=back; back=t; front.classList.add('front'); back.classList.remove('front'); }
    function mark(){
      btns.forEach(function(b,k){ b.classList.toggle('on',k===ch); b.classList.toggle('done',k<ch); if(k>=ch) b.querySelector('.t b').style.width='0'; });
      slide.classList.toggle('closing',ch===14);
    }
    function cue(i){ ch=i; if(+back.dataset.ch===i){ swap(); back.pause(); } else load(front,i);
      try{ front.currentTime=0; }catch(e){} if(!api.held) playSafe(front); mark(); if(i<14) load(back,i+1); }
    function go(i){ api.finished=false; cue(i); }
    function ended(){
      if(ch<14){ cue(ch+1); return; }
      api.finished=true;                       // closing done: on to slide 5 (or wait if paused)
      if(playing) show(cur+1);
    }
    [front,back].forEach(function(v){
      v.addEventListener('ended',function(){ if(v===front && active) ended(); });
      v.addEventListener('error',function(){ if(v===front && active) setTimeout(ended,800); });
    });
    var lastT=-1, stall=0;
    setInterval(function(){
      if(!active||api.held||api.finished) return;
      if(front.paused){ playSafe(front); return; }
      if(front.currentTime===lastT){ if(++stall>=8){ stall=0; ended(); } } else stall=0;
      lastT=front.currentTime;
    },1000);
    (function tick(){
      if(active){
        var d=front.duration, t=front.currentTime||0, b=btns[ch]&&btns[ch].querySelector('.t b');
        if(b&&d>0) b.style.width=Math.min(100,t/d*100)+'%';
        var ft=START[ch]+t; bar.style.transition='none'; bar.style.width=Math.min(100,ft/TOTAL*100)+'%';
        var k=-1; for(var i=0;i<CAPTIONS.length;i++){ if(CAPTIONS[i][0]<=ft && ft<CAPTIONS[i][1]){ k=i; break; } }
        if(k!==capIdx){ capIdx=k; if(k<0) capEl.classList.remove('on'); else { capEl.textContent=CAPTIONS[k][2]; capEl.classList.add('on'); } }
      }
      requestAnimationFrame(tick);
    })();
    api.start=function(){ active=true; api.finished=false; api.held=false; capIdx=-1; capEl.classList.remove('on');
      front.classList.add('front'); back.classList.remove('front'); load(front,0); load(back,1); ch=0; mark(); playSafe(front); };
    api.stop=function(){ active=false; front.pause(); back.pause(); capEl.classList.remove('on'); };
    api.play=function(){ api.held=false; if(active && !api.finished) playSafe(front); };
    api.pause=function(){ api.held=true; front.pause(); };
    // load the first clip early so the hand-off from slide 4 is clean
    load(front,0); load(back,1); front.classList.add('front');
    return api;
  })();

  // Captions on/off (lower right, shown on the film only). On by default.
  var ccBtn=document.getElementById('cc');
  ccBtn.addEventListener('click',function(e){ e.stopPropagation(); wake();
    var off=document.body.classList.toggle('nocc'); ccBtn.setAttribute('aria-pressed',off?'false':'true'); });
  ccBtn.addEventListener('pointerdown',function(e){ e.stopPropagation(); });
  nav.addEventListener('pointerdown',function(e){ e.stopPropagation(); });
'''
FILM = FILM.replace("nav.addEventListener('pointerdown'", "document.getElementById('chapters').addEventListener('pointerdown'")
anchor = "  // Manual navigation pauses autoplay"
assert anchor in P
P = P.replace(anchor, FILM + "\n" + anchor, 1)
src = src[:src.index("<script>\n(function(){")] + P

# 6. offline cache: own key, hash of everything it serves
os.makedirs(os.path.join(ROOT, "home-video"), exist_ok=True)
open(os.path.join(ROOT, "home-video/index.html"), "w").write(src)
h = hashlib.sha1()
for rel in ["home-video/index.html", "home-video/captions.js", "home-video/video/closing.mp4"] + [f"central-fill/video/ch-{i:02d}.mp4" for i in range(14)]:
    h.update(open(os.path.join(ROOT, rel), "rb").read())
for f in sorted(os.listdir(os.path.join(ROOT, "home/media"))):
    h.update(open(os.path.join(ROOT, "home/media", f), "rb").read())
sw = open(os.path.join(ROOT, "central-fill/sw.js")).read()  # central-fill's worker answers byte ranges from the cache
sw = re.sub(r"var CACHE = 'ashp-central-fill-[0-9a-f]+';", f"var CACHE = 'ashp-home-video-{h.hexdigest()[:10]}';", sw)
sw = sw.replace("'ashp-central-fill-'", "'ashp-home-video-'").replace("(central-fill)", "(home-video)")
open(os.path.join(ROOT, "home-video/sw.js"), "w").write(sw)
print("ok")
