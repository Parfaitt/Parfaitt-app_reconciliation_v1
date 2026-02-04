from abc import ABC, abstractmethod

class BasePartnerProcessor(ABC):

    @abstractmethod
    def process(self) -> dict:
        """
        Doit retourner un dictionnaire contenant :
        df_pmt
        df_partner
        df_matched
        df_unmatched
        df_losses
        """
        pass
