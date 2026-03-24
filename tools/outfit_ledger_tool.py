"""
OutfitLedgerTool
----------------
Records every Supervisor-approved outfit on Hedera Consensus Service (HCS).

Why Hedera HCS?
  • Append-only  — messages can never be deleted or modified by anyone.
  • Trustless timestamp — time comes from Hedera's consensus nodes, not your server.
  • Publicly verifiable — anyone can look up a tx_id on hashscan.io.
  • Audit trail — creates a permanent, tamper-proof history of all recommendations.

What gets recorded (per outfit):
  • outfit_id, user_id
  • shoe_type, shoe_color
  • outfit items (list of names)
  • style, occasion
  • ISO-8601 UTC timestamp
  • agent version

One-time setup (run once to create your HCS topic):
    python -c "
    from hashgraph.sdk import Client, AccountId, PrivateKey, TopicCreateTransaction
    import os
    client = Client.for_testnet()
    client.set_operator(AccountId.from_string(os.environ['HEDERA_ACCOUNT_ID']),
                        PrivateKey.from_string(os.environ['HEDERA_PRIVATE_KEY']))
    tx      = TopicCreateTransaction().execute(client)
    receipt = tx.get_receipt(client)
    print('Your HEDERA_TOPIC_ID:', receipt.topic_id)
    "
    → Copy the printed ID into your .env as HEDERA_TOPIC_ID.

Required env vars:
  HEDERA_NETWORK      - "testnet" (free) or "mainnet"
  HEDERA_ACCOUNT_ID   - e.g.  "0.0.1234567"   (from portal.hedera.com)
  HEDERA_PRIVATE_KEY  - ED25519 private key string
  HEDERA_TOPIC_ID     - e.g.  "0.0.9876543"   (created above)

Install dependency:
  pip install hedera-sdk-py
"""

import json
import hashlib
import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone


# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class LedgerRecord:
    """Exactly what gets written to the Hedera topic as a JSON message."""
    outfit_id:  str
    user_id:    str
    shoe_type:  str
    shoe_color: str
    items:      list   # list of outfit item name strings
    style:      str
    occasion:   str
    timestamp:  str    # ISO-8601 UTC  e.g. "2025-11-14T09:23:11.442Z"
    agent_ver:  str = "1.0.0"


# ── Tool ──────────────────────────────────────────────────────────────────────

class OutfitLedgerTool:
    """
    Writes an approved outfit recommendation to Hedera Consensus Service.

    Usage:
        store = DataStore()
        store.write("OutfitRecommendationEngine", { "outfits": [...] })
        store.write("ShoeVisionAnalyzer", { "shoe_type": "ankle_boot", ... })
        tool = OutfitLedgerTool()
        result = await tool.run({"_user_id": "usr_123"}, store)
        # result["tx_id"]        = "0.0.4821391@1731577391.884521000"
        # result["explorer_url"] = "https://hashscan.io/testnet/transaction/..."
    """

    async def run(self, inputs: dict, store) -> dict:
        # Pull outfit and shoe data from the shared DataStore
        outfit  = (store.by_tool("OutfitRecommendationEngine") or {}).get("outfits", [{}])[0]
        shoe    = store.by_tool("ShoeVisionAnalyzer") or {}

        # Build the record that will be stored on Hedera
        record = LedgerRecord(
            outfit_id  = outfit.get("id", ""),
            user_id    = inputs.get("_user_id", ""),
            shoe_type  = shoe.get("shoe_type", ""),
            shoe_color = shoe.get("primary_color", ""),
            items      = [i["name"] for i in outfit.get("items", [])],
            style      = outfit.get("category", ""),
            occasion   = (outfit.get("occasions") or [""])[0],
            timestamp  = datetime.now(timezone.utc).isoformat(),
        )

        # ── Dev mode: skip Hedera if credentials aren't set ───────────────────
        hedera_account  = os.getenv("HEDERA_ACCOUNT_ID", "")
        hedera_key      = os.getenv("HEDERA_PRIVATE_KEY", "")
        hedera_topic    = os.getenv("HEDERA_TOPIC_ID", "")
        hedera_network  = os.getenv("HEDERA_NETWORK", "testnet")

        if not all([hedera_account, hedera_key, hedera_topic]):
            return self._ok({
                "tx_id":        None,
                "topic_id":     hedera_topic or "not-configured",
                "outfit_id":    record.outfit_id,
                "timestamp":    record.timestamp,
                "record_hash":  self._hash(record),
                "network":      hedera_network,
                "explorer_url": None,
                "note":         "Hedera credentials not configured — ledger write skipped in dev mode",
            })

        # ── Production: submit to Hedera ──────────────────────────────────────
        tx_id = await self._submit_to_hedera(record, hedera_account, hedera_key, hedera_topic, hedera_network)

        return self._ok({
            "tx_id":        tx_id,
            "topic_id":     hedera_topic,
            "outfit_id":    record.outfit_id,
            "timestamp":    record.timestamp,
            "record_hash":  self._hash(record),
            "network":      hedera_network,
            "explorer_url": f"https://hashscan.io/{hedera_network}/transaction/{tx_id}",
        })

    async def _submit_to_hedera(
        self,
        record: LedgerRecord,
        account_id: str,
        private_key: str,
        topic_id: str,
        network: str,
    ) -> str:
        """
        Serialise the record to JSON and submit it as an HCS message.
        Returns the Hedera transaction ID string.

        Requires: pip install hedera-sdk-py
        """
        from hashgraph.sdk import (
            Client, AccountId, PrivateKey,
            TopicMessageSubmitTransaction, TopicId,
        )

        # Connect to Hedera network
        client = Client.for_testnet() if network == "testnet" else Client.for_mainnet()
        client.set_operator(
            AccountId.from_string(account_id),
            PrivateKey.from_string(private_key),
        )

        # Serialise the full record as compact JSON
        payload = json.dumps(asdict(record), separators=(",", ":"))

        # Submit message to HCS topic
        tx = (
            TopicMessageSubmitTransaction()
            .set_topic_id(TopicId.from_string(topic_id))
            .set_message(payload)
            .execute(client)
        )
        await tx.get_receipt(client)
        return str(tx.transaction_id)

    @staticmethod
    def _hash(record: LedgerRecord) -> str:
        """
        SHA-256 fingerprint of the record payload (first 16 hex chars).
        Store this alongside the tx_id so you can prove the payload hasn't changed.
        """
        payload = json.dumps(
            asdict(record), sort_keys=True, separators=(",", ":")
        ).encode()
        return hashlib.sha256(payload).hexdigest()[:16]

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _ok(data: dict) -> dict:
        return {"ok": True, **data}

    @staticmethod
    def _err(msg: str) -> dict:
        return {"ok": False, "error": msg}
