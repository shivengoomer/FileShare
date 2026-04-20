/**
 * Example Node.js Worker (using BullMQ) 
 * Requirement 6: After upload, call FastAPI /analyze-file
 */
const { Worker } = require('bullmq');
const axios = require('axios');

const FASTAPI_URL = process.env.FASTAPI_URL || 'http://localhost:8000';

const worker = new Worker('file-uploads', async (job) => {
  const { roomId, fileId, originalFilename } = job.data;
  
  console.log(`Analyzing file ${fileId} from room ${roomId}...`);

  try {
    // 1. Call FastAPI Analysis Endpoint
    const response = await axios.post(`${FASTAPI_URL}/rooms/${roomId}/analyze-file/${fileId}`);
    
    const { file_type, confidence, threat_score, tags } = response.data;

    // 2. Save response into your Node/MongoDB DB if needed
    // In this project, the FastAPI service already saves to PostgreSQL.
    // If you have a separate MongoDB, you'd do:
    // await db.collection('files').updateOne(
    //   { id: fileId },
    //   { $set: { fileType: file_type, confidence, threatScore: threat_score, tags, isQuarantined: threat_score > 0.85 } }
    // );

    console.log(`Analysis complete for ${originalFilename}: ${file_type} (conf: ${confidence})`);
  } catch (error) {
    console.error(`Failed to analyze file ${fileId}:`, error.message);
    throw error;
  }
}, {
  connection: {
    host: process.env.REDIS_HOST || 'localhost',
    port: process.env.REDIS_PORT || 6379,
  }
});

console.log('File intelligence worker started...');
