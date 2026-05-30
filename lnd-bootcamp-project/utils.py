import os
import grpc
import codecs
import json
from decimal import Decimal
# from typing import Optional, Dict, Any
# import asyncio
import lightning_pb2_grpc as lnrpc
from fastapi import FastAPI, HTTPException, Request
from dotenv import load_dotenv
import lightning_pb2 as ln

load_dotenv()

def convert_to_satoshis(amount: float, currency: str) -> int:
    """
    Convert an amount from Congolese Francs (CDF) or US Dollars (USD) to Satoshis.
    
    Args:
        amount (float): The amount to convert.
        currency (str): The currency code ('USD' or 'CDF').
        
    Returns:
        int: The equivalent amount in Satoshis.
        
    Raises:
        ValueError: If an unsupported currency is provided.
    """
    currency = currency.upper()
    
    # Conversion rates (Satoshis per 1 unit of currency)
    # In a production environment, these should be fetched from a real-time price API.
    # Default values are placeholders.
    usd_to_sats = Decimal(os.getenv("USD_TO_SATS", 1600)) # Example: 1 USD = 1600 sats
    cdf_to_sats = Decimal(os.getenv("CDF_TO_SATS", 5.0))   # Example: 1 CDF = 5 sats
    bif_to_sats = Decimal(os.getenv("BIF_TO_SATS", 0.002)) # Example: 1 BIF = 0.002 sats
    
    if currency == 'USD':
        return int(amount * usd_to_sats)
    elif currency == 'CDF':
        return int(amount * cdf_to_sats)
    elif currency == 'BIF':
        return int(amount * bif_to_sats)
    else:
        raise ValueError(f"Unsupported currency: {currency}. Supported currencies are 'USD', 'CDF', and 'BIF'.")
    
class LNDConnection:
    def __init__(self):
        self.channel = None
        self.stub = None
        self._connect()
    
    def _connect(self):
        """Establish connection to LND node"""
        try:
            # Read TLS certificate
            tls_cert_path = os.path.expanduser(os.getenv("LND_TLS_CERT_PATH_DEST","~/.lnd/tls.cert"))
            with open(tls_cert_path, 'rb') as f:
                cert = f.read()
            
            # Read macaroon
            macaroon_path = os.path.expanduser(os.getenv("LND_MACAROON_PATH_DEST", "~/.lnd/data/chain/bitcoin/regtest/admin.macaroon"))
            with open(macaroon_path, 'rb') as f:
                macaroon_bytes = f.read()
                self.macaroon = codecs.encode(macaroon_bytes, 'hex')
            
            # Create SSL credentials
            ssl_creds = grpc.ssl_channel_credentials(cert)
            
            # Create channel
            self.channel = grpc.secure_channel('127.0.0.1:10002', ssl_creds)
            
            # Create stub
            self.stub = lnrpc.LightningStub(self.channel)
            
        except Exception as e:
            print(f"Failed to connect to LND: {e}")
            raise
    
    def _get_metadata(self):
        """Get authentication metadata"""
        return [('macaroon', self.macaroon)]
    
    def get_info(self):
        """Get node information"""
        try:
            request = ln.GetInfoRequest()
            response = self.stub.GetInfo(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get node info: {str(e)}")
    
    def create_invoice(self, amount: int, memo: str = "", expiry: int = 3600):
        """Create a new invoice"""
        try:
            request = ln.Invoice(
                value=amount,
                memo=memo,
                expiry=expiry
            )
            response = self.stub.AddInvoice(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to create invoice: {str(e)}")
    
    def lookup_invoice(self, r_hash: str):
        """Look up an invoice by hash"""
        try:
            r_hash_bytes = codecs.decode(r_hash, 'hex')
            request = ln.PaymentHash(r_hash=r_hash_bytes)
            response = self.stub.LookupInvoice(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to lookup invoice: {str(e)}")
    
    def send_payment(self, payment_request: str, amount: int = None):
        """Send a payment"""
        try:
            request = ln.SendRequest(
                payment_request=payment_request,
                amt=amount
            )
            response = self.stub.SendPaymentSync(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to send payment: {str(e)}")
    
    def list_invoices(self, num_max_invoices: int = 100):
        """List invoices"""
        try:
            request = ln.ListInvoiceRequest(num_max_invoices=num_max_invoices)
            response = self.stub.ListInvoices(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to list invoices: {str(e)}")
    
    def list_payments(self, max_payments: int = 100):
        """List payments"""
        try:
            request = ln.ListPaymentsRequest(max_payments=max_payments)
            response = self.stub.ListPayments(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to list payments: {str(e)}")
    
    def get_balance(self):
        """Get wallet balance"""
        try:
            request = ln.WalletBalanceRequest()
            response = self.stub.WalletBalance(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get balance: {str(e)}")
    
    def get_channel_balance(self):
        """Get channel balance"""
        try:
            request = ln.ChannelBalanceRequest()
            response = self.stub.ChannelBalance(request, metadata=self._get_metadata())
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get channel balance: {str(e)}")


# Initialize LND destination connection
lnd_dest = LNDConnection()

