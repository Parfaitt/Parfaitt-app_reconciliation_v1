
from .ifutur_payin import ifuturPayinProcessor
from .ifutur_payout import ifuturPayoutProcessor
from .waveci_payin import waveciPayinProcessor


def get_processor(file_name, data_file, partner_file):
    file_name = file_name.lower()
    
    
    if 'ifutur' in file_name and 'payin' in file_name:
        return ifuturPayinProcessor(data_file, partner_file)
    if 'ifutur' in file_name and 'payout' in file_name:
        return ifuturPayoutProcessor(data_file, partner_file)
    if 'waveci' in file_name and 'payin' in file_name:
        return waveciPayinProcessor(data_file, partner_file)
    
    
    else:
        raise ValueError("Type de partenaire non reconnu")