require("dotenv").config();
const {
  Client,
  PrivateKey,
  AccountId,
  TopicCreateTransaction,
} = require("@hashgraph/sdk");

async function main() {
  const accountId = process.env.HEDERA_ACCOUNT_ID;
  const privateKey = process.env.HEDERA_PRIVATE_KEY;

  if (!accountId || !privateKey) {
    throw new Error("Missing Hedera credentials in .env");
  }

  const client = Client.forTestnet();
  client.setOperator(AccountId.fromString(accountId), PrivateKey.fromString(privateKey));

  const tx = await new TopicCreateTransaction().execute(client);
  const receipt = await tx.getReceipt(client);

  console.log("✅ Topic created!");
  console.log("Topic ID:", receipt.topicId.toString());
}

main();