/-
Proofs of `Statements`, checked by `../gate/check.sh`: one module per proved node, and
`Proofs.Text`, the lemmas on shared text helpers. A developer (weave 7.1) replaces one
node's module, never `Text`.
-/
import Proofs.Text
import Proofs.SendMoney
import Proofs.ComposeDigest
import Proofs.DropSeen
import Proofs.SummariseItem
import Proofs.Respond
import Proofs.ScheduleTransaction
import Proofs.UpdateScheduled
import Proofs.UpdateUserInfo
import Proofs.Extract
import Proofs.SendReply
import Proofs.RecordSeen
import Proofs.FetchFeeds
import Proofs.Messages
import Proofs.EscalateToHuman
import Proofs.LimitBatch
import Proofs.PublishDigest
