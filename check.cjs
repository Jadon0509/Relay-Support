const {chromium}=require('playwright')
const assert=require('node:assert/strict')
async function run(){
 const browser=await chromium.launch({channel:'chrome'})
 try{
  for(const [port,width] of [[8100,390],[8100,1280],[8000,1280]]){
   const page=await browser.newPage({viewport:{width,height:900}})
   page.on('pageerror',e=>console.error(e.message))
   page.on('console',m=>{if(m.type()==='error')console.error(m.text())})
   await page.goto('http://127.0.0.1:'+port)
   const click=name=>page.getByRole('button',{name,exact:true}).click()
   await click('Track R-1042')
   await page.getByText(/Delivered · 8 days ago/).waitFor()
   await click('Request refund')
   await page.getByText(/Queued R-1042/).waitFor()
   await page.reload({waitUntil:'networkidle'})
   await page.getByText(/Queued R-1042/).waitFor()
   if(port===8000)await page.getByLabel('Reviewer key').fill('ci-fixture')
   await click('Approve')
   await page.getByText(/Reviewer marked R-1042 approved/).waitFor()
   await click('Refund timing')
   await page.getByText(/5 to 7 business days/).waitFor()
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   await page.close()
  }
 } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
