const card = document.getElementById('card');
const dashboard = document.getElementById('dashboard');
const loginForm = document.getElementById('loginForm');
const registerForm = document.getElementById('registerForm');

function showSignup(){card.classList.add('active');}
function showLogin(){card.classList.remove('active');}
document.getElementById('showSignup').addEventListener('click', showSignup);
document.getElementById('curtainSignUp').addEventListener('click', showSignup);
document.getElementById('showLogin').addEventListener('click', showLogin);
document.getElementById('curtainSignIn').addEventListener('click', showLogin);

function showMessage(id, message, success=false){
  const el=document.getElementById(id);
  el.textContent=message;
  el.classList.toggle('success',success);
}
async function api(path, body){
  const response=await fetch(path,{
    method: body ? 'POST' : 'GET',
    headers: body ? {'Content-Type':'application/json'} : {},
    credentials:'same-origin',
    body: body ? JSON.stringify(body) : undefined
  });
  const data=await response.json().catch(()=>({detail:'Unexpected server response'}));
  if(!response.ok) throw new Error(data.detail || 'Request failed');
  return data;
}
function enterApp(user){
  card.classList.add('hidden');
  dashboard.classList.remove('hidden');
  document.getElementById('welcomeText').textContent=`Welcome, ${user.full_name}. Your JARVIS session is active.`;
}
loginForm.addEventListener('submit', async event=>{
  event.preventDefault();
  showMessage('loginMessage','');
  const data=Object.fromEntries(new FormData(loginForm).entries());
  try{
    const result=await api('/api/auth/login',data);
    enterApp(result.user);
  }catch(error){showMessage('loginMessage',error.message);}
});
registerForm.addEventListener('submit', async event=>{
  event.preventDefault();
  showMessage('registerMessage','');
  const data=Object.fromEntries(new FormData(registerForm).entries());
  try{
    const result=await api('/api/auth/register',data);
    enterApp(result.user);
  }catch(error){showMessage('registerMessage',error.message);}
});
document.getElementById('logoutButton').addEventListener('click',async()=>{
  try{await api('/api/auth/logout',{});}catch(error){console.error(error);}
  dashboard.classList.add('hidden');
  card.classList.remove('hidden');
  showLogin();
  loginForm.reset();
  registerForm.reset();
});
(async()=>{
  try{
    const result=await api('/api/auth/me');
    enterApp(result.user);
  }catch(_){/* No active session; show the sign-in screen. */}
})();
