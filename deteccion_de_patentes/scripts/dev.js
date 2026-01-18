#!/usr/bin/env node

// scripts/dev.js - Script para desarrollo simultáneo
const { spawn } = require('child_process');
const path = require('path');

console.log('🚀 Iniciando entorno de desarrollo completo...\n');

// Colores para la terminal
const colors = {
  reset: '\x1b[0m',
  red: '\x1b[31m',
  green: '\x1b[32m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  magenta: '\x1b[35m',
  cyan: '\x1b[36m'
};

function logWithColor(color, prefix, message) {
  console.log(`${color}[${prefix}]${colors.reset} ${message}`);
}

// Función para iniciar un proceso
function startProcess(name, command, args, cwd, color) {
  const process = spawn(command, args, {
    cwd: cwd,
    stdio: ['ignore', 'pipe', 'pipe'],
    shell: true
  });

  process.stdout.on('data', (data) => {
    const message = data.toString().trim();
    if (message) {
      logWithColor(color, name, message);
    }
  });

  process.stderr.on('data', (data) => {
    const message = data.toString().trim();
    if (message) {
      logWithColor(colors.red, `${name}-ERROR`, message);
    }
  });

  process.on('close', (code) => {
    if (code !== 0) {
      logWithColor(colors.red, name, `Proceso terminado con código ${code}`);
    }
  });

  return process;
}

// Rutas del proyecto
const projectRoot = path.resolve(__dirname, '..');
const frontendPath = path.join(projectRoot, 'frontend');

// 1. Iniciar Firebase Functions (emulador)
logWithColor(colors.blue, 'FIREBASE', 'Iniciando Firebase Functions Emulator...');
const firebaseProcess = startProcess(
  'FIREBASE', 
  'firebase', 
  ['emulators:start', '--only=functions'], 
  projectRoot, 
  colors.blue
);

// 2. Esperar un poco y luego iniciar el frontend
setTimeout(() => {
  logWithColor(colors.green, 'FRONTEND', 'Iniciando servidor de desarrollo de React...');
  const frontendProcess = startProcess(
    'FRONTEND', 
    'npm', 
    ['run', 'dev'], 
    frontendPath, 
    colors.green
  );
}, 3000);

// Información para el usuario
setTimeout(() => {
  console.log('\n' + '='.repeat(60));
  console.log('🎉 ENTORNO DE DESARROLLO INICIADO');
  console.log('='.repeat(60));
  console.log(`${colors.green}Frontend:${colors.reset} http://localhost:5173`);
  console.log(`${colors.blue}Firebase Functions:${colors.reset} http://localhost:5001/digitala-spa/us-central1`);
  console.log(`${colors.cyan}Endpoints disponibles:${colors.reset}`);
  console.log('  • Ping: http://localhost:5001/digitala-spa/us-central1/ping_api');
  console.log('  • Health: http://localhost:5001/digitala-spa/us-central1/health_api');
  console.log('  • Test: http://localhost:5001/digitala-spa/us-central1/test_api');
  console.log('  • Detect: http://localhost:5001/digitala-spa/us-central1/detect_patents_api');
  console.log('  • Info: http://localhost:5001/digitala-spa/us-central1/info_api');
  console.log('\n💡 Presiona Ctrl+C para detener todos los procesos');
  console.log('='.repeat(60) + '\n');
}, 5000);

// Manejar cierre
process.on('SIGINT', () => {
  console.log('\n🛑 Cerrando procesos...');
  firebaseProcess.kill();
  process.exit();
});