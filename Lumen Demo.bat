@echo off
rem Opens Lumen on made-up demo leads (data\demo.db). Your real data\lumen.db is not touched.
cd /d "%~dp0"
if not exist web\dist\index.html (
  pushd web
  call npm install
  call npm run build
  popd
)
set LUMEN_DB=data\demo.db
set LUMEN_MODEL=data\demo-model.pt
if not exist data\demo.db py -3.12 -m lumen.seed
start "" pyw -3.12 -m lumen.desktop
