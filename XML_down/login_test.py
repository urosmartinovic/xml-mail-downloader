import ssl,imaplib

server = 'imap.gmail.com'
port=993
context = ssl.create_default_context()
mail=imaplib.IMAP4_SSL(server,port,ssl_context=context)


mail.login('urosmrtn3@gmail.com','lmgw vvjg kvpu qwna')
mail.select('inbox')
print("successfully logged in")
mail.logout()






