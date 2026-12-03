/**
 * DatabasePage.tsx – Dedicated page for Supabase stock database exploration.
 */
import React from 'react';
import { motion } from 'framer-motion';
import StockDatabasePanel from '../components/StockDatabasePanel';

const DatabasePage: React.FC = () => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      className="w-full min-h-screen pb-20"
    >
      <StockDatabasePanel />
    </motion.div>
  );
};

export default DatabasePage;
