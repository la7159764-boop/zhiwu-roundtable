/* Embedded in the offline file. Source positions and indices come from studio_book.py. */
(()=>{
 const book=window.studioBook
 if(!book)return
 const dialog=document.querySelector('#book')
 const canvas=dialog.querySelector('canvas')
 const gap=dialog.querySelector('#gap'),sheet=dialog.querySelector('#sheet')
 const count=book.sheets
 const output=dialog.querySelector('output')
 sheet.max=count
 sheet.value=Math.floor(count/2)
 const button=document.querySelector('#inspect')
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,preserveDrawingBuffer:true})
 if(!gl)return
 button.hidden=false
 let yaw=.85,pitch=.44,scale=1,pointer
 const vertices=[]
 for(const [part,[positions,triangles]] of Object.entries(book.parts)){
   for(let i=0;i<triangles.length;i+=4){
     const id=triangles[i]
     const group=part==='leaves'?Math.floor(id/8)+1:part==='boards'&&id<16?(id<8?-1:-2):-3
     const color=book.palette[triangles[i+3]]
     for(let j=0;j<3;j++){
       const a=3*triangles[i+j]
       vertices.push(positions[a]/1000-15.94,positions[a+2]/1000-137,98.5-positions[a+1]/1000,...color,group)
     }
   }
 }
 const program=gl.createProgram()
 function shader(type,source){
   const s=gl.createShader(type)
   gl.shaderSource(s,source)
   gl.compileShader(s)
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s))
   gl.attachShader(program,s)
 }
 shader(gl.VERTEX_SHADER,`#version 300 es
 layout(location=0) in vec3 pos;
 layout(location=1) in vec3 albedo;
 layout(location=2) in float id;
 uniform vec4 spin;
 uniform vec4 slice;
 out vec3 c;
 out vec3 v;
 void main(){
   vec3 p=pos;
   float d=slice.x;
   bool selected=id==slice.y;
   float shift=id>0.0?((id-.5)/slice.z-.5)*1.40+.30*sign(id-slice.y):id==-1.?-1.05:id==-2.?1.05:0.;
   p.x+=shift*d;
   if (id==-3.)p.z+=d*.65;
   if (selected)p.y+=d*.45;
   c=selected&&d>.01?vec3(.82,.235,.067):albedo;
   float a=spin.x, b=spin.y;
   p.xz=mat2(cos(a),-sin(a),sin(a),cos(a))*p.xz;
   p.yz=mat2(cos(b),sin(b),-sin(b),cos(b))*p.yz;
   v=p;
   float dist=715.-p.z;
   gl_Position=vec4(p.x*spin.w/spin.z,p.y*spin.w,(dist-697.)*1.35,dist);
 }`)
 shader(gl.FRAGMENT_SHADER,`#version 300 es
 precision highp float;
 in vec3 c;
 in vec3 v;
 out vec4 col;
 void main(){
   vec3 n=normalize(cross(dFdx(v),dFdy(v)));
   vec3 l=normalize(vec3(-.45,.78,.57));
   float soft=.42+.66*max(0.,dot(n,l))+.21*n.y;
   float rim=pow(1.-abs(n.z),3.);
   float glint=pow(max(0.,dot(normalize(l+vec3(0,0,1)),n)),36.);
   vec3 light=c*soft+vec3(.095,.077,.042)*(rim+glint);
   col=vec4(pow(light,vec3(.4545)),1.);
 }`)
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('Book renderer')
 gl.useProgram(program)
 gl.enable(gl.DEPTH_TEST)
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW)
 for(const [i,n,off] of [[0,3,0],[1,3,3],[2,1,6]]){
   gl.enableVertexAttribArray(i)
   gl.vertexAttribPointer(i,n,gl.FLOAT,false,28,off*4)
 }
 const spin=gl.getUniformLocation(program,'spin'),slice=gl.getUniformLocation(program,'slice')
 function draw(){
   if(!dialog.open)return
   const dpr=Math.min(2,devicePixelRatio)
   const w=Math.round(canvas.clientWidth*dpr),h=Math.round(canvas.clientHeight*dpr)
   if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
   gl.viewport(0,0,w,h)
   gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
   gl.uniform4f(spin,yaw,pitch,w/h,3.35*scale*Math.min(1,w/h))
   gl.uniform4f(slice,+gap.value,+sheet.value,count,0)
   gl.drawArrays(gl.TRIANGLES,0,vertices.length/7)
   output.textContent=sheet.value+' / '+count
 }
 function reset(){
   yaw=.85;pitch=.44;scale=1;gap.value=122;sheet.value=count/2;draw()
 }
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);pointer=[e.clientX,e.clientY]}
 canvas.onpointermove=e=>{
   if(!pointer)return
   yaw+=(e.clientX-pointer[0])*.009
   pitch+=(e.clientY-pointer[1])*.009
   pointer=[e.clientX,e.clientY]
   draw()
 }
 canvas.onpointerup=canvas.onpointercancel=()=>{pointer=null}
 canvas.onwheel=e=>{e.preventDefault();scale=Math.max(.48,Math.min(3,scale*Math.exp(-e.deltaY*.0015)));draw()}
 gap.oninput=sheet.oninput=draw
 window.addEventListener('resize',draw)
 button.onclick=()=>{dialog.showModal();reset()}
 dialog.querySelector('#close').onclick=()=>dialog.close()
 dialog.querySelector('#origin').onclick=reset
 dialog.querySelector('#bound').onclick=()=>{gap.value=0;draw()}
 dialog.addEventListener('keydown',e=>e.stopPropagation())
})()
