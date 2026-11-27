const base = '/api'
export async function api<T>(path:string, init:RequestInit={}):Promise<T>{
  const response=await fetch(`${base}${path}`,init)
  if(!response.ok){let message=`Request failed (${response.status})`;try{const body=await response.json();message=body.detail||message}catch{};throw new Error(message)}
  return response.json()
}
export const money=(v:any)=>v===null||v===undefined?'—':new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(Number(v))
