const express = require('express');
const http = require('http');
const socketIo = require('socket.io');
const cors = require('cors');
const helmet = require('helmet');
const dotenv = require('dotenv');

const connectDB = require('./config/db');

// Import routes
const authRoutes = require('./routes/authRoutes');
const farmerRoutes = require('./routes/farmerRoutes');
const cropRoutes = require('./routes/cropRoutes');
const marketRoutes = require('./routes/marketRoutes');
const marketplaceRoutes = require('./routes/marketplaceRoutes');
const weatherRoutes = require('./routes/weatherRoutes');
const recommendationRoutes = require('./routes/recommendationRoutes');
const notificationRoutes = require('./routes/notificationRoutes');
const adminRoutes = require('./routes/adminRoutes');

dotenv.config();

const app = express();
const server = http.createServer(app);

// Configure CORS for Express and Socket.IO
const corsOptions = {
  origin: '*', // Allow all origins for local testing convenience
  methods: ['GET', 'POST', 'PUT', 'DELETE'],
  allowedHeaders: ['Content-Type', 'Authorization']
};

app.use(cors(corsOptions));
app.use(helmet({
  contentSecurityPolicy: false // Disable CSP restrictions for development ease
}));
app.use(express.json());

// Base Route
app.get('/', (req, res) => {
  res.status(200).json({
    message: 'AgriSmart India AI Backend Engine API Online.',
    status: 'healthy',
    time: new Date().toISOString()
  });
});

// Register API Routes
app.use('/api/auth', authRoutes);
app.use('/api/farmer', farmerRoutes);
app.use('/api/crops', cropRoutes);
app.use('/api/market', marketRoutes);
app.use('/api/marketplace', marketplaceRoutes);
app.use('/api/weather', weatherRoutes);
app.use('/api/recommendations', recommendationRoutes);
app.use('/api/notifications', notificationRoutes);
app.use('/api/admin', adminRoutes);

// Error Handling Middleware
app.use((err, req, res, next) => {
  console.error('Unhandled Server Error:', err);
  res.status(500).json({ error: 'Internal Server Error' });
});

// Configure Socket.IO
const io = socketIo(server, {
  cors: corsOptions
});

global.io = io; // Expose globally for use in routes

io.on('connection', (socket) => {
  console.log(`🔌 New client connected: ${socket.id}`);
  
  // Custom room setup (e.g. users join their userId room for private notifications)
  socket.on('join', (userId) => {
    socket.join(userId);
    console.log(`👤 Client joined private room: ${userId}`);
  });

  socket.on('disconnect', () => {
    console.log(`🔌 Client disconnected: ${socket.id}`);
  });
});

// Simulate Live Price Updates every 15 seconds to represent market activity
const BASELINE_PRICES = require('./routes/cropRoutes').BASELINE_PRICES;
setInterval(() => {
  if (io) {
    const liveCrops = Object.keys(BASELINE_PRICES).map(crop => {
      const base = BASELINE_PRICES[crop];
      const fluc = (Math.random() * 4) - 2; // -2% to +2% change
      const currentPrice = Math.round(base * (1 + fluc/100));
      return {
        cropName: crop,
        currentPrice,
        change: parseFloat(fluc.toFixed(2)),
        trend: fluc >= 0 ? 'UP' : 'DOWN'
      };
    });
    
    io.emit('price_update', liveCrops);
  }
}, 15000);

const PORT = process.env.PORT || 5050;

// Start Server
const startServer = async () => {
  // Connect to DB
  await connectDB();
  
  server.listen(PORT, () => {
    console.log(`🚀 AgriSmart Backend running on port ${PORT}`);
  });
};

startServer();
