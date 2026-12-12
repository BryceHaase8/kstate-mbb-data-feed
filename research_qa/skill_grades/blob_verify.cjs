// Research connector byte-verification helper. For local checkouts prefer native git hash-object.
function decode64(s){const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",a=[];let v=0,bits=0;for(const c of s){if(c==="=")break;const n=alphabet.indexOf(c);if(n<0)continue;v=(v<<6)|n;bits+=6;if(bits>=8){bits-=8;a.push((v>>>bits)&255);}}return a;}

function sha1(bytes){const b=bytes.slice(),len=b.length*8;b.push(128);while(b.length%64!==56)b.push(0);for(let i=7;i>=0;i--)b.push(Math.floor(len/2**(8*i))&255);let h=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0];const rot=(x,n)=>(x<<n)|(x>>>(32-n));for(let o=0;o<b.length;o+=64){const w=new Int32Array(80);for(let i=0;i<16;i++)w[i]=(b[o+i*4]<<24)|(b[o+i*4+1]<<16)|(b[o+i*4+2]<<8)|b[o+i*4+3];for(let i=16;i<80;i++)w[i]=rot(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);let [a,c,d,e,f]=h;for(let i=0;i<80;i++){let g,k;if(i<20){g=(c&d)|(~c&e);k=0x5a827999}else if(i<40){g=c^d^e;k=0x6ed9eba1}else if(i<60){g=(c&d)|(c&e)|(d&e);k=0x8f1bbcdc}else{g=c^d^e;k=0xca62c1d6}const t=(rot(a,5)+g+f+k+w[i])|0;f=e;e=d;d=rot(c,30);c=a;a=t;}h=h.map((x,i)=>(x+[a,c,d,e,f][i])|0);}return h.map(x=>(x>>>0).toString(16).padStart(8,"0")).join("");}

function utf8(b){let out="";for(let i=0;i<b.length;){let c=b[i++];if(c<128){out+=String.fromCharCode(c);continue;}let n=c<224?1:c<240?2:3;let v=c&((1<<(6-n))-1);while(n--)v=(v<<6)|(b[i++]&63);out+=String.fromCodePoint(v);}return out;}

function verified(x){if(x.encoding!=="base64")throw Error("Not base64");const b=decode64(x.content);const actual=sha1([...Array.from("blob "+b.length+"\0").map(c=>c.charCodeAt(0)),...b]);if(actual!==x.sha)throw Error("Blob hash mismatch: "+actual+" != "+x.sha);return utf8(b);}
module.exports={verified,sha1};
