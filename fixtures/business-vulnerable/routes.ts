import express from 'express';
const app = express();
app.patch('/payments/:id/refund', authenticate, async (req, res) => {
  return Payment.update({where:{id:req.params.id,userId:req.user.id},data:{amount:req.body.amount}});
});
