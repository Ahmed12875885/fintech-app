from flask import Flask, request, render_template_string
from functools import reduce

app = Flask(__name__)

class Database:

    _instance = None

    def __new__(cls):

        if cls._instance is None:

            cls._instance = super(Database, cls).__new__(cls)

            cls._instance.accounts = {}

            cls._instance.next_id = 1

        return cls._instance


db = Database()


class AccountBuilder:

    def __init__(self):

        self.account = {}
 
    def set_name(self, name):

        self.account["name"] = name

        return self

    def set_balance(self, balance):

        self.account["balance"] = balance

        return self

    def build(self):

        self.account["id"] = db.next_id

        db.next_id += 1

        return self.account


PremiumAccount = type(
    "PremiumAccount",
    (),
    {
        "type": "Premium",
        "feature": "Unlimited Transactions"
    }
)


class TransactionInterface:

    def execute(self, account, amount):
        pass


class DepositService(TransactionInterface):

    def execute(self, account, amount):

        account["balance"] += amount

        return account


class WithdrawService(TransactionInterface):

    def execute(self, account, amount):

        if amount > account["balance"]:
            return None

        account["balance"] -= amount

        return account


class TransactionCommand:

    def __init__(self, service, account, amount):

        self.service = service
        self.account = account
        self.amount = amount

    def execute(self):

        return self.service.execute(
            self.account,
            self.amount
        )


class BankingFacade:

    def create_account(self, name, balance):

        builder = AccountBuilder()

        account = builder.set_name(name).set_balance(balance).build()

        db.accounts[account["id"]] = account

        return account

    def deposit(self, acc_id, amount):

        account = db.accounts.get(int(acc_id))

        if not account:
            return None

        command = TransactionCommand(
            DepositService(),
            account,
            amount
        )

        return command.execute()

    def withdraw(self, acc_id, amount):

        account = db.accounts.get(int(acc_id))

        if not account:
            return None

        command = TransactionCommand(
            WithdrawService(),
            account,
            amount
        )

        return command.execute()

    def delete(self, acc_id):

        if int(acc_id) in db.accounts:

            del db.accounts[int(acc_id)]

            return True

        return False


bank = BankingFacade()


HTML = """

<!DOCTYPE html>
<html>
<head>
<title>FinTech Banking App</title>

<style>

body{
    font-family:Arial;
    background:#f1f5f9;
    padding:30px;
}

.container{
    width:420px;
    margin:auto;
    background:white;
    padding:20px;
    border-radius:10px;
}

input{
    width:95%;
    padding:10px;
    margin-top:10px;
}

button{
    width:100%;
    padding:10px;
    margin-top:10px;
    background:#2563eb;
    color:white;
    border:none;
    cursor:pointer;
}

.box{
    background:#e2e8f0;
    padding:10px;
    margin-top:10px;
    border-radius:5px;
    white-space:pre-wrap;
}

h2{
    text-align:center;
}

</style>

</head>

<body>

<div class="container">

<h2>FinTech Banking App</h2>

{% if message %}
<div class="box">
<pre>{{ message }}</pre>
</div>
{% endif %}

<form action="/create_account" method="POST">

<input type="text" name="name" placeholder="Name">

<input type="number" name="balance" placeholder="Balance">

<button type="submit">Create Account</button>

</form>

<form action="/deposit" method="POST">

<input type="number" name="id" placeholder="Account ID">

<input type="number" name="amount" placeholder="Deposit Amount">

<button type="submit">Deposit</button>

</form>

<form action="/withdraw" method="POST">

<input type="number" name="id" placeholder="Account ID">

<input type="number" name="amount" placeholder="Withdraw Amount">

<button type="submit">Withdraw</button>

</form>

<form action="/delete" method="POST">

<input type="number" name="id" placeholder="Account ID">

<button type="submit">Delete Account</button>

</form>

<form action="/accounts">

<button type="submit">Show Accounts</button>

</form>

<form action="/analytics">

<button type="submit">Show Analytics</button>

</form>

</div>

</body>
</html>

"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/create_account", methods=["POST"])
def create_account():

    name = request.form["name"]
    balance = float(request.form["balance"])

    account = bank.create_account(name, balance)

    message = f"""Account Created

ID: {account['id']}
Name: {account['name']}
Balance: {account['balance']}"""

    return render_template_string(HTML, message=message)


@app.route("/deposit", methods=["POST"])
def deposit():

    acc_id = request.form["id"]
    amount = float(request.form["amount"])

    result = bank.deposit(acc_id, amount)

    if not result:
        return render_template_string(HTML, message="Account Not Found")

    message = f"""Deposit Success

New Balance: {result['balance']}"""

    return render_template_string(HTML, message=message)


@app.route("/withdraw", methods=["POST"])
def withdraw():

    acc_id = request.form["id"]
    amount = float(request.form["amount"])

    result = bank.withdraw(acc_id, amount)

    if not result:
        return render_template_string(HTML, message="Insufficient Balance")

    message = f"""Withdraw Success

New Balance: {result['balance']}"""

    return render_template_string(HTML, message=message)


@app.route("/delete", methods=["POST"])
def delete():

    acc_id = request.form["id"]

    result = bank.delete(acc_id)

    if result:
        return render_template_string(HTML, message="Account Deleted")

    return render_template_string(HTML, message="Account Not Found")


@app.route("/accounts")
def accounts():

    text = ""

    for acc in db.accounts.values():

        text += f"""ID: {acc['id']}
Name: {acc['name']}
Balance: {acc['balance']}

-----------------------
"""

    return render_template_string(HTML, message=text)


@app.route("/analytics")
def analytics():

    balances = list(map(lambda x: x["balance"], db.accounts.values()))

    rich_accounts = list(filter(lambda x: x > 1000, balances))

    total_balance = reduce(lambda a, b: a + b, balances, 0)

    message = f"""Analytics

All Balances: {balances}

Rich Accounts: {rich_accounts}

Total Balance: {total_balance}"""

    return render_template_string(HTML, message=message)


if __name__ == "__main__":
    app.run()