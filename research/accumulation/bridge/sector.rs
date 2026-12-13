// New opt-in compiled strategy. Coefficients are bounded. Only the independent
// verifier may promote the answer to a universal conservation law.
use std::io::{self,BufRead};
fn test(rule:u32,r:u32,f:&[i32],range:Vec<u32>)->(u32,u32,u32){
 let mut seen=0;
 for n in range{
  let mask=(1u32<<n)-1;
  for x in 0..=mask{
   let rot=(x>>1)|((x&1)<<(n-1));
   if (x^rot).count_ones()*2!=n{continue}
   seen+=1;
   let mut h=0i64;
   for i in 0..n{
    let at=|j:u32|(x>>(j%n))&1;
    let (mut a,mut b)=(0,0);
    for j in i..i+r{
     a=a*2+at(j);
     let l=4*at(j+n-1)+2*at(j)+at(j+1);
     b=b*2+((rule>>l)&1);
    }
    h+=i64::from(f[b as usize])-i64::from(f[a as usize]);
   }
   if h!=0{return (n,x,seen)}
  }
 }
 (0,0,seen)
}
fn main(){
 for line in io::stdin().lock().lines().map_while(Result::ok){
  let v:Vec<i32>=line.split_whitespace().map(|s|s.parse().expect("integer")).collect();
  let (k,r,q)=(v[0] as u32,v[1] as u32,v[2]);
  assert!(k<256&&(2..=6).contains(&r)&&v.len()==3+(1<<r));
  let f=&v[3..];let ns=if q==-1 {vec![4*((r+3)/2)]}else{assert!([0,4,8,12].contains(&q));(1..=(q as u32)/4).map(|j|4*j).collect()};
  let start=std::time::Instant::now();
  let (n,x,c)=test(k,r,f,ns);println!("{n} {x} {c} {}",start.elapsed().as_nanos())
 }
}
