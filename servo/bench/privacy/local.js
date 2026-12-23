// Runs the PrivacyTests servers on this machine without changing their code.
//
//   node --require ./local.js index.js
//
// CERTIFICATE and KEY name the files to use in place of the Let's Encrypt ones, and CHANNEL
// the port on which each connection stands in for one of the websockets their runner opens.
const fs = require('fs');
const net = require('net');
const Module = require('module');
const { EventEmitter } = require('events');

const read = fs.readFileSync;
fs.readFileSync = (path, ...rest) => {
  if (String(path).startsWith('/etc/letsencrypt/')) {
    path = String(path).endsWith('privkey.pem') ? process.env.KEY : process.env.CERTIFICATE;
  }
  return read(path, ...rest);
};

class WebSocketServer extends EventEmitter {
  constructor () {
    super();
    net.createServer(socket => {
      socket.on('error', () => {});
      // One message a line. The server spreads some over several.
      const send = message => socket.write(JSON.stringify(JSON.parse(message)) + '\n');
      this.emit('connection', { on () {}, send });
    }).listen(Number(process.env.CHANNEL), '127.0.0.1');
  }
}

const load = Module._load;
Module._load = function (name, ...rest) {
  if (name === 'ws') {
    return { WebSocketServer };
  }
  // Draws the page of results, which nothing here asks for.
  if (name === '../scripts/render.js') {
    return { contentPage: () => '' };
  }
  return load.call(this, name, ...rest);
};
