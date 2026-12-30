#include "teedata_browser.h"

#include <base/color.h>
#include <base/io.h>
#include <base/mem.h>
#include <base/str.h>

#include <engine/external/json-parser/json.h>
#include <engine/graphics.h>
#include <engine/gfx/image_loader.h>
#include <engine/shared/json.h>
#include <engine/storage.h>
#include <engine/textrender.h>

#include <game/client/animstate.h>
#include <game/client/components/menus.h>
#include <game/client/components/skins.h>
#include <game/client/components/skins7.h>
#include <game/client/gameclient.h>
#include <game/client/render.h>
#include <game/client/ui.h>
#include <game/client/ui_listbox.h>
#include <game/localization.h>

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <vector>

namespace
{
constexpr int MAX_PARALLEL_PREVIEWS = 4;

struct SSkinPartTextures
{
	IGraphics::CTextureHandle m_Body;
	IGraphics::CTextureHandle m_BodyOutline;
	IGraphics::CTextureHandle m_Feet;
	IGraphics::CTextureHandle m_FeetOutline;
	IGraphics::CTextureHandle m_Hands;
	IGraphics::CTextureHandle m_HandsOutline;
	IGraphics::CTextureHandle m_Eyes;
};

struct SPreviewSlot
{
	std::shared_ptr<IHttpRequest> m_pRequest;
	int m_Index = -1;
};

std::vector<SSkinPartTextures> s_vSkinParts;
std::vector<bool> s_vAssetVisible;
SPreviewSlot s_aPreviewSlots[MAX_PARALLEL_PREVIEWS];

IGraphics::CTextureHandle UploadAtlasCrop(IGraphics *pGraphics, const CImageInfo &Src, int BaseX, int BaseY, int BaseW, int BaseH, const char *pName)
{
	const size_t PixelSize = Src.PixelSize();
	if(PixelSize == 0 || Src.m_Width < 8 || Src.m_Height < 4 || !Src.m_pData)
		return IGraphics::CTextureHandle();

	const int X = (int)((long long)BaseX * Src.m_Width / 256);
	const int Y = (int)((long long)BaseY * Src.m_Height / 128);
	const int W = std::max(1, (int)((long long)BaseW * Src.m_Width / 256));
	const int H = std::max(1, (int)((long long)BaseH * Src.m_Height / 128));
	if(X < 0 || Y < 0 || X + W > (int)Src.m_Width || Y + H > (int)Src.m_Height)
		return IGraphics::CTextureHandle();

	CImageInfo Dst;
	Dst.m_Width = W;
	Dst.m_Height = H;
	Dst.m_Format = Src.m_Format;
	Dst.m_pData = static_cast<uint8_t *>(malloc((size_t)W * (size_t)H * PixelSize));
	if(!Dst.m_pData)
		return IGraphics::CTextureHandle();

	const size_t SrcStride = (size_t)Src.m_Width * PixelSize;
	const size_t DstStride = (size_t)W * PixelSize;
	for(int Row = 0; Row < H; ++Row)
	{
		mem_copy(Dst.m_pData + (size_t)Row * DstStride, Src.m_pData + (size_t)(Y + Row) * SrcStride + (size_t)X * PixelSize, DstStride);
	}
	return pGraphics->LoadTextureRawMove(Dst, 0, pName);
}

IGraphics::CTextureHandle UploadScaledPreview(IGraphics *pGraphics, CImageInfo &Src, int MaxDim, const char *pName)
{
	const size_t PixelSize = Src.PixelSize();
	if(PixelSize == 0 || !Src.m_pData || Src.m_Width == 0 || Src.m_Height == 0)
		return IGraphics::CTextureHandle();

	if((int)Src.m_Width <= MaxDim && (int)Src.m_Height <= MaxDim)
		return pGraphics->LoadTextureRawMove(Src, 0, pName);

	const float Scale = (float)MaxDim / (float)std::max(Src.m_Width, Src.m_Height);
	const int DstW = std::max(1, (int)std::lround((float)Src.m_Width * Scale));
	const int DstH = std::max(1, (int)std::lround((float)Src.m_Height * Scale));

	CImageInfo Dst;
	Dst.m_Width = DstW;
	Dst.m_Height = DstH;
	Dst.m_Format = Src.m_Format;
	Dst.m_pData = static_cast<uint8_t *>(malloc((size_t)DstW * (size_t)DstH * PixelSize));
	if(!Dst.m_pData)
		return pGraphics->LoadTextureRawMove(Src, 0, pName);

	for(int y = 0; y < DstH; ++y)
	{
		const int SrcY = std::min((int)Src.m_Height - 1, (int)((long long)y * Src.m_Height / DstH));
		const uint8_t *pSrcRow = Src.m_pData + (size_t)SrcY * Src.m_Width * PixelSize;
		uint8_t *pDstRow = Dst.m_pData + (size_t)y * DstW * PixelSize;
		for(int x = 0; x < DstW; ++x)
		{
			const int SrcX = std::min((int)Src.m_Width - 1, (int)((long long)x * Src.m_Width / DstW));
			mem_copy(pDstRow + (size_t)x * PixelSize, pSrcRow + (size_t)SrcX * PixelSize, PixelSize);
		}
	}

	free(Src.m_pData);
	Src.m_pData = nullptr;
	return pGraphics->LoadTextureRawMove(Dst, 0, pName);
}

void UnloadSkinParts(IGraphics *pGraphics, SSkinPartTextures &Parts)
{
	if(Parts.m_Body.IsValid())
		pGraphics->UnloadTexture(&Parts.m_Body);
	if(Parts.m_BodyOutline.IsValid())
		pGraphics->UnloadTexture(&Parts.m_BodyOutline);
	if(Parts.m_Feet.IsValid())
		pGraphics->UnloadTexture(&Parts.m_Feet);
	if(Parts.m_FeetOutline.IsValid())
		pGraphics->UnloadTexture(&Parts.m_FeetOutline);
	if(Parts.m_Hands.IsValid())
		pGraphics->UnloadTexture(&Parts.m_Hands);
	if(Parts.m_HandsOutline.IsValid())
		pGraphics->UnloadTexture(&Parts.m_HandsOutline);
	if(Parts.m_Eyes.IsValid())
		pGraphics->UnloadTexture(&Parts.m_Eyes);
}

void BuildEncodedDatabaseUrl(const char *pRelPath, char *pOut, int OutSize)
{
	str_copy(pOut, "https://teedata.net/databasev2", OutSize);
	int Out = str_length(pOut);
	static const char s_aHex[] = "0123456789ABCDEF";
	for(int i = 0; pRelPath[i] != '\0' && Out + 4 < OutSize; ++i)
	{
		const unsigned char c = (unsigned char)pRelPath[i];
		const bool Unreserved = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') ||
					c == '-' || c == '_' || c == '.' || c == '~' || c == '/';
		if(Unreserved)
		{
			pOut[Out++] = (char)c;
		}
		else
		{
			pOut[Out++] = '%';
			pOut[Out++] = s_aHex[(c >> 4) & 0xF];
			pOut[Out++] = s_aHex[c & 0xF];
		}
	}
	pOut[Out] = '\0';
}


// Decode and re-encode every downloaded image through DDNet's libpng loader.
// This expands palette PNGs to RGB/RGBA and strips chunks/options that older
// pnglite-based clients cannot handle.
bool NormalizePngForPnglite(const unsigned char *pData, size_t Length, std::vector<unsigned char> &vOutput)
{
	if(!pData || Length < 8)
		return false;

	CByteBufferReader Reader(pData, Length);
	CImageInfo Image;
	int PngliteIncompatible = 0;
	if(!CImageLoader::LoadPng(Reader, "TeeData download", Image, PngliteIncompatible) || !Image.m_pData)
	{
		free(Image.m_pData);
		Image.m_pData = nullptr;
		return false;
	}

	CByteBufferWriter Writer;
	const bool Saved = CImageLoader::SavePng(Writer, Image);
	free(Image.m_pData);
	Image.m_pData = nullptr;
	if(!Saved || Writer.Size() == 0)
		return false;

	vOutput.assign(Writer.Data(), Writer.Data() + Writer.Size());
	return true;
}

bool EnsureSaveFolder(IStorage *pStorage, const char *pPath)
{
	if(pStorage->FolderExists(pPath, IStorage::TYPE_SAVE))
		return true;
	pStorage->CreateFolder(pPath, IStorage::TYPE_SAVE);
	return pStorage->FolderExists(pPath, IStorage::TYPE_SAVE);
}

bool WriteNormalizedPng(IStorage *pStorage, CTeeDataBrowser::ECategory Category, const char *pPath, const std::vector<unsigned char> &vPng)
{
	if(Category == CTeeDataBrowser::CATEGORY_SKINS)
	{
		if(!EnsureSaveFolder(pStorage, "skins"))
			return false;
	}
	else
	{
		if(!EnsureSaveFolder(pStorage, "assets"))
			return false;
		if(Category == CTeeDataBrowser::CATEGORY_GAMESKINS)
		{
			if(!EnsureSaveFolder(pStorage, "assets/game"))
				return false;
		}
		else if(Category == CTeeDataBrowser::CATEGORY_ENTITIES)
		{
			if(!EnsureSaveFolder(pStorage, "assets/entities"))
				return false;
		}
	}

	IOHANDLE File = pStorage->OpenFile(pPath, IOFLAG_WRITE, IStorage::TYPE_SAVE);
	if(!File)
		return false;
	const unsigned PngSize = (unsigned)vPng.size();
	const bool Written = io_write(File, vPng.data(), PngSize) == PngSize;
	io_close(File);
	if(!Written)
		pStorage->RemoveFile(pPath, IStorage::TYPE_SAVE);
	return Written;
}
}

CTeeDataBrowser::CTeeDataBrowser() = default;

const char *CTeeDataBrowser::CategoryKey(ECategory Category)
{
	switch(Category)
	{
	case CATEGORY_GAMESKINS: return "gameskins";
	case CATEGORY_ENTITIES: return "entities";
	case CATEGORY_SKINS:
	default: return "skins";
	}
}

const char *CTeeDataBrowser::CategoryApiKey(ECategory Category)
{
	switch(Category)
	{
	case CATEGORY_GAMESKINS: return "gameskin";
	case CATEGORY_ENTITIES: return "entity";
	case CATEGORY_SKINS:
	default: return "skin";
	}
}

const char *CTeeDataBrowser::SortKey(ESort Sort)
{
	return Sort == SORT_NAME ? "name" : "date";
}

void CTeeDataBrowser::OnReset()
{
	ClearPreviews();
	if(m_pRequest)
		m_pRequest->Abort();
	m_pRequest = nullptr;
	if(m_pDownload)
		m_pDownload->Abort();
	m_pDownload = nullptr;
	m_DownloadIndex = -1;
	m_Loading = false;
}

void CTeeDataBrowser::OnShutdown()
{
	OnReset();
}

void CTeeDataBrowser::OnRender()
{
	PollRequest();
	PollDownload();
}

void CTeeDataBrowser::BuildRequestUrl(char *pBuf, int BufSize) const
{
	const char *pQuery = m_SearchInput.GetString();
	while(*pQuery == ' ')
		pQuery++;

	const bool Searching = pQuery[0] != '\0';
	const int Limit = Searching ? PAGE_SIZE_SEARCH : PAGE_SIZE_LISTING;
	// The public catalog shows approved assets. Without this filter the API
	// also returns pending/declined uploads, some of which are not publicly
	// available from the file host yet.
	str_format(pBuf, BufSize, "https://teedata.net/api/%s/read?page=%d&limit=%d&sort=%s&status=accepted",
		CategoryApiKey(m_Category), m_Page, Limit, SortKey(m_Sort));

	if(Searching)
	{
		char aEscaped[192];
		EscapeUrl(aEscaped, pQuery);
		const int Length = str_length(pBuf);
		if(Length < BufSize)
			str_format(pBuf + Length, BufSize - Length, "&name=%s", aEscaped);
	}
}

void CTeeDataBrowser::RequestPage()
{
	ClearPreviews();
	if(m_pRequest)
		m_pRequest->Abort();

	char aUrl[512];
	BuildRequestUrl(aUrl, sizeof(aUrl));

	m_pRequest = HttpGet(aUrl);
	m_pRequest->Timeout(CTimeout{4000, 20000, 0, 0});
	m_pRequest->MaxResponseSize(4 * 1024 * 1024);
	m_pRequest->LogProgress(HTTPLOG::FAILURE);
	Http()->Run(m_pRequest);

	m_Loading = true;
	str_copy(m_aStatus, Localize("Loading..."));
}

static const json_value *JsonObjectGet(const json_value *pObject, const char *pKey)
{
	if(!pObject || pObject->type != json_object)
		return nullptr;
	for(unsigned i = 0; i < pObject->u.object.length; i++)
	{
		if(str_comp(pObject->u.object.values[i].name, pKey) == 0)
			return pObject->u.object.values[i].value;
	}
	return nullptr;
}

void CTeeDataBrowser::ExtractAssets(const json_value *pCollection)
{
	const json_value *pResult = JsonObjectGet(pCollection, "result");
	if(pResult && pResult->type == json_object)
		pCollection = pResult;

	const json_value *pTotal = JsonObjectGet(pCollection, "totalCount");
	if(pTotal && pTotal->type == json_integer)
		m_TotalCount = (int)pTotal->u.integer;

	const json_value *pItems = JsonObjectGet(pCollection, "items");
	if(!pItems || pItems->type != json_array)
		return;

	for(unsigned i = 0; i < pItems->u.array.length && (int)m_vAssets.size() < MAX_ASSETS; i++)
	{
		const json_value *pItem = pItems->u.array.values[i];
		const json_value *pName = JsonObjectGet(pItem, "name");
		const json_value *pFile = JsonObjectGet(pItem, "file_path");
		if(!pName || pName->type != json_string || !pFile || pFile->type != json_string)
			continue;
		if(!str_endswith(pFile->u.string.ptr, ".png"))
			continue;

		SAsset Asset;
		str_copy(Asset.m_aName, pName->u.string.ptr);
		Asset.m_aAuthor[0] = '\0';
		const json_value *pAuthor = JsonObjectGet(pItem, "author");
		const json_value *pAuthorName = nullptr;
		if(pAuthor && pAuthor->type == json_object)
			pAuthorName = JsonObjectGet(pAuthor, "name");
		else if(pAuthor && pAuthor->type == json_string)
			pAuthorName = pAuthor;
		if(!pAuthorName)
			pAuthorName = JsonObjectGet(pItem, "author_name");
		if(!pAuthorName)
			pAuthorName = JsonObjectGet(pItem, "username");
		if(!pAuthorName)
		{
			const json_value *pUser = JsonObjectGet(pItem, "user");
			if(pUser && pUser->type == json_object)
				pAuthorName = JsonObjectGet(pUser, "name");
		}
		if(pAuthorName && pAuthorName->type == json_string)
			str_copy(Asset.m_aAuthor, pAuthorName->u.string.ptr);
		else
		{
			const json_value *pAuthorId = JsonObjectGet(pItem, "author_id");
			if(pAuthorId && pAuthorId->type == json_integer)
				str_format(Asset.m_aAuthor, sizeof(Asset.m_aAuthor), "#%lld", (long long)pAuthorId->u.integer);
			else if(pAuthorId && pAuthorId->type == json_string)
				str_copy(Asset.m_aAuthor, pAuthorId->u.string.ptr);
		}
		str_copy(Asset.m_aFilePath, pFile->u.string.ptr);
		Asset.m_Installed = false;
		m_vAssets.push_back(Asset);
	}
}

void CTeeDataBrowser::ParseResponse(const unsigned char *pData, size_t Length)
{
	ClearPreviews();
	m_vAssets.clear();
	m_TotalCount = 0;

	// TeeData API responses wrap the collection in a top-level "result":
	// { "result": { "totalCount": N, "items": [...] } }.
	if(!pData || Length == 0)
	{
		str_copy(m_aStatus, Localize("Could not read the asset catalog"));
		return;
	}

	json_value *pRoot = JsonParse((const char *)pData, Length);
	if(!pRoot)
	{
		str_copy(m_aStatus, Localize("Could not read the asset catalog"));
		return;
	}

	const json_value *pCollection = JsonObjectGet(pRoot, "result");
	if(!pCollection)
		pCollection = pRoot; // Also accept an unwrapped collection response.

	const json_value *pItems = JsonObjectGet(pCollection, "items");
	if(pCollection->type != json_object || !pItems || pItems->type != json_array)
	{
		json_value_free(pRoot);
		str_copy(m_aStatus, Localize("Could not read the asset catalog"));
		return;
	}

	ExtractAssets(pCollection);
	json_value_free(pRoot);

	RefreshInstalled();
	str_format(m_aStatus, sizeof(m_aStatus), m_TotalCount == 1 ? Localize("%d result") : Localize("%d results"), m_TotalCount);
}

void CTeeDataBrowser::PollRequest()
{
	if(!m_pRequest)
		return;
	if(!m_pRequest->Done())
		return;

	m_Loading = false;
	if(m_pRequest->State() == EHttpState::DONE && m_pRequest->StatusCode() >= 200 && m_pRequest->StatusCode() < 300)
	{
		unsigned char *pResult = nullptr;
		size_t ResultLength = 0;
		m_pRequest->Result(&pResult, &ResultLength);
		str_copy(m_aLoadedQuery, m_SearchInput.GetString());
		while(m_aLoadedQuery[0] == ' ')
			str_copy(m_aLoadedQuery, &m_aLoadedQuery[1]);
		m_LoadedPage = m_Page;
		ParseResponse(pResult, ResultLength);
	}
	else if(m_pRequest->State() != EHttpState::ABORTED)
	{
		ClearPreviews();
		m_vAssets.clear();
		str_copy(m_aStatus, Localize("Failed to reach teedata.net"));
	}
	m_pRequest = nullptr;
}

bool CTeeDataBrowser::StoragePath(const SAsset &Asset, char *pBuf, int BufSize) const
{
	char aSafe[96];
	int Out = 0;
	for(int i = 0; Asset.m_aName[i] != '\0' && Out < (int)sizeof(aSafe) - 1; i++)
	{
		const char c = Asset.m_aName[i];
		const bool Safe = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-' || c == '.';
		aSafe[Out++] = Safe ? c : '_';
	}
	aSafe[Out] = '\0';

	// Collapse the sanitising into something that cannot escape the folder.
	if(aSafe[0] == '\0' || str_comp(aSafe, ".") == 0 || str_comp(aSafe, "..") == 0)
		return false;
	for(int i = 0; aSafe[i] != '\0'; i++)
	{
		if(aSafe[i] != '_' && aSafe[i] != '.')
			break;
		if(aSafe[i + 1] == '\0')
			return false;
	}

	switch(m_Category)
	{
	case CATEGORY_GAMESKINS:
		str_format(pBuf, BufSize, "assets/game/%s.png", aSafe);
		return true;
	case CATEGORY_ENTITIES:
		str_format(pBuf, BufSize, "assets/entities/%s.png", aSafe);
		return true;
	case CATEGORY_SKINS:
	default:
		str_format(pBuf, BufSize, "skins/%s.png", aSafe);
		return true;
	}
}

void CTeeDataBrowser::RefreshInstalled()
{
	for(SAsset &Asset : m_vAssets)
	{
		char aPath[IO_MAX_PATH_LENGTH];
		Asset.m_Installed = StoragePath(Asset, aPath, sizeof(aPath)) && Storage()->FileExists(aPath, IStorage::TYPE_SAVE);
	}
}

void CTeeDataBrowser::ReloadAssetList(ECategory Category)
{
	if(Category == CATEGORY_SKINS)
	{
		GameClient()->m_Skins.Refresh([]() {});
		GameClient()->m_Skins7.Refresh([]() {});
	}
	else if(Category == CATEGORY_GAMESKINS)
		GameClient()->m_Menus.ClearCustomItems(1); // ASSETS_TAB_GAME
	else if(Category == CATEGORY_ENTITIES)
		GameClient()->m_Menus.ClearCustomItems(0); // ASSETS_TAB_ENTITIES
}

static bool HasPngSignature(const unsigned char *pData, size_t Length)
{
	static const unsigned char s_aSignature[8] = {0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A};
	return Length >= sizeof(s_aSignature) && mem_comp(pData, s_aSignature, sizeof(s_aSignature)) == 0;
}

void CTeeDataBrowser::StartDownload(int Index)
{
	if(m_pDownload || Index < 0 || Index >= (int)m_vAssets.size())
		return;

	const SAsset &Asset = m_vAssets[Index];
	if(!StoragePath(Asset, m_aDownloadPath, sizeof(m_aDownloadPath)))
	{
		str_copy(m_aStatus, Localize("Invalid asset name"));
		return;
	}

	// Only accept files from the active asset category and reject traversal
	// before appending the catalog path to the file host.
	char aExpectedPrefix[32];
	str_format(aExpectedPrefix, sizeof(aExpectedPrefix), "/%s/", CategoryKey(m_Category));
	if(!str_startswith(Asset.m_aFilePath, aExpectedPrefix) || str_find(Asset.m_aFilePath, "..") || str_find(Asset.m_aFilePath, "\\"))
	{
		str_copy(m_aStatus, Localize("Invalid asset name"));
		return;
	}

	char aUrl[1024];
	BuildEncodedDatabaseUrl(Asset.m_aFilePath, aUrl, sizeof(aUrl));

	m_pDownload = HttpGet(aUrl);
	m_pDownload->WriteToFileAndMemory(Storage(), m_aDownloadPath, IStorage::TYPE_SAVE);
	m_pDownload->ValidateBeforeOverwrite(true);
	m_pDownload->Timeout(CTimeout{8000, 30000, 0, 0});
	m_pDownload->MaxResponseSize(16 * 1024 * 1024);
	m_pDownload->LogProgress(HTTPLOG::FAILURE);
	Http()->Run(m_pDownload);
	m_DownloadIndex = Index;

	str_format(m_aStatus, sizeof(m_aStatus), Localize("Downloading %s..."), Asset.m_aName);
}

void CTeeDataBrowser::FinishDownload(bool Success)
{
	const ECategory Category = m_Category;
	m_pDownload->OnValidation(Success);
	m_pDownload = nullptr;
	m_DownloadIndex = -1;

	if(Success)
	{
		ReloadAssetList(Category);
		RefreshInstalled();
		str_copy(m_aStatus, Localize("Download finished"));
	}
	else
	{
		str_copy(m_aStatus, Localize("Downloaded file is not a valid PNG"));
	}
}

void CTeeDataBrowser::ValidateDownload()
{
	unsigned char *pData = nullptr;
	size_t Length = 0;
	m_pDownload->Result(&pData, &Length);

	std::vector<unsigned char> vNormalizedPng;
	if(!HasPngSignature(pData, Length) || !NormalizePngForPnglite(pData, Length, vNormalizedPng))
	{
		FinishDownload(false);
		return;
	}

	// Discard the raw download. The normalized PNG is written below instead.
	const ECategory Category = m_Category;
	m_pDownload->OnValidation(false);
	m_pDownload = nullptr;
	m_DownloadIndex = -1;

	if(!WriteNormalizedPng(Storage(), Category, m_aDownloadPath, vNormalizedPng))
	{
		str_copy(m_aStatus, Localize("Could not save the downloaded PNG"));
		return;
	}

	ReloadAssetList(Category);
	RefreshInstalled();
	str_copy(m_aStatus, Localize("Download finished"));
}

void CTeeDataBrowser::PollDownload()
{
	if(!m_pDownload || !m_pDownload->Done())
		return;

	if(m_pDownload->State() == EHttpState::DONE && m_pDownload->StatusCode() >= 200 && m_pDownload->StatusCode() < 300)
	{
		ValidateDownload();
	}
	else
	{
		if(m_pDownload->State() != EHttpState::ABORTED && m_pDownload->State() == EHttpState::DONE)
			FinishDownload(false);
		else
		{
			m_pDownload = nullptr;
			m_DownloadIndex = -1;
			str_copy(m_aStatus, Localize("Download failed"));
		}
	}
}

void CTeeDataBrowser::ClearPreviews()
{
	if(m_pPreviewRequest)
	{
		m_pPreviewRequest->Abort();
		m_pPreviewRequest = nullptr;
	}
	for(SPreviewSlot &Slot : s_aPreviewSlots)
	{
		if(Slot.m_pRequest)
		{
			Slot.m_pRequest->Abort();
			Slot.m_pRequest = nullptr;
		}
		Slot.m_Index = -1;
	}
	m_PreviewIndex = -1;
	m_PreviewFallbackFull = false;
	for(SSkinPartTextures &Parts : s_vSkinParts)
		UnloadSkinParts(Graphics(), Parts);
	s_vSkinParts.clear();
	s_vAssetVisible.clear();
	for(SAsset &Asset : m_vAssets)
	{
		if(Asset.m_PreviewTexture.IsValid())
			Graphics()->UnloadTexture(&Asset.m_PreviewTexture);
		Asset.m_PreviewAspect = 1.0f;
		Asset.m_PreviewRequested = false;
		Asset.m_PreviewFailed = false;
	}
}

void CTeeDataBrowser::PollPreview()
{
	if(s_vSkinParts.size() != m_vAssets.size())
		s_vSkinParts.resize(m_vAssets.size());
	if(s_vAssetVisible.size() != m_vAssets.size())
		s_vAssetVisible.assign(m_vAssets.size(), false);

	// 1. Collect completed parallel preview requests
	for(SPreviewSlot &Slot : s_aPreviewSlots)
	{
		if(!Slot.m_pRequest || !Slot.m_pRequest->Done())
			continue;

		std::shared_ptr<IHttpRequest> pFinished = std::move(Slot.m_pRequest);
		Slot.m_pRequest = nullptr;
		const int Idx = Slot.m_Index;
		Slot.m_Index = -1;

		if(Idx < 0 || Idx >= (int)m_vAssets.size())
			continue;

		SAsset &Asset = m_vAssets[Idx];
		bool Loaded = false;
		const EHttpState State = pFinished->State();
		const bool Ok = State == EHttpState::DONE && pFinished->StatusCode() >= 200 && pFinished->StatusCode() < 300;
		unsigned char *pData = nullptr;
		size_t DataSize = 0;
		if(Ok)
			pFinished->Result(&pData, &DataSize);

		if(Ok && pData && DataSize >= 8 && HasPngSignature(pData, DataSize))
		{
			CImageInfo Info;
			if(Graphics()->LoadPng(Info, pData, DataSize, Asset.m_aName) && Info.m_pData != nullptr && Info.m_Width > 0 && Info.m_Height > 0)
			{
				Asset.m_PreviewAspect = (float)Info.m_Width / (float)Info.m_Height;
				if(m_Category == CATEGORY_SKINS)
				{
					SSkinPartTextures &Parts = s_vSkinParts[Idx];
					UnloadSkinParts(Graphics(), Parts);
					Parts.m_Body = UploadAtlasCrop(Graphics(), Info, 0, 0, 96, 96, Asset.m_aName);
					Parts.m_BodyOutline = UploadAtlasCrop(Graphics(), Info, 96, 0, 96, 96, Asset.m_aName);
					Parts.m_Feet = UploadAtlasCrop(Graphics(), Info, 192, 32, 64, 32, Asset.m_aName);
					Parts.m_FeetOutline = UploadAtlasCrop(Graphics(), Info, 192, 64, 64, 32, Asset.m_aName);
					Parts.m_Hands = UploadAtlasCrop(Graphics(), Info, 192, 0, 32, 32, Asset.m_aName);
					Parts.m_HandsOutline = UploadAtlasCrop(Graphics(), Info, 224, 0, 32, 32, Asset.m_aName);
					Parts.m_Eyes = UploadAtlasCrop(Graphics(), Info, 64, 96, 32, 32, Asset.m_aName);
					Loaded = Parts.m_Body.IsValid();
					free(Info.m_pData);
					Info.m_pData = nullptr;
				}
				else
				{
					Asset.m_PreviewTexture = UploadScaledPreview(Graphics(), Info, 256, Asset.m_aName);
					Loaded = Asset.m_PreviewTexture.IsValid();
				}
			}
		}

		if(!Loaded)
		{
			if(State == EHttpState::ABORTED)
				Asset.m_PreviewRequested = false;
			else
				Asset.m_PreviewFailed = true;
		}
	}

	// 2. Fill free slots, prioritizing currently visible rows first
	for(SPreviewSlot &Slot : s_aPreviewSlots)
	{
		if(Slot.m_pRequest)
			continue;

		int Pick = -1;
		for(int Pass = 0; Pass < 2 && Pick == -1; ++Pass)
		{
			for(int i = 0; i < (int)m_vAssets.size(); ++i)
			{
				if(Pass == 0 && !s_vAssetVisible[i])
					continue;
				SAsset &Asset = m_vAssets[i];
				const bool HasSkin = m_Category == CATEGORY_SKINS && i < (int)s_vSkinParts.size() && s_vSkinParts[i].m_Body.IsValid();
				if(Asset.m_PreviewRequested || Asset.m_PreviewFailed || HasSkin || Asset.m_PreviewTexture.IsValid())
					continue;
				if(Asset.m_aFilePath[0] != '/' || str_find(Asset.m_aFilePath, "..") || str_find(Asset.m_aFilePath, "\\"))
				{
					Asset.m_PreviewFailed = true;
					continue;
				}
				Pick = i;
				break;
			}
		}

		if(Pick == -1)
			break;

		SAsset &Asset = m_vAssets[Pick];
		Asset.m_PreviewRequested = true;

		char aUrl[1024];
		BuildEncodedDatabaseUrl(Asset.m_aFilePath, aUrl, sizeof(aUrl));

		Slot.m_pRequest = HttpGet(aUrl);
		Slot.m_pRequest->Timeout(CTimeout{10000, 45000, 0, 0});
		Slot.m_pRequest->MaxResponseSize(32 * 1024 * 1024);
		Slot.m_pRequest->LogProgress(HTTPLOG::FAILURE);
		Http()->Run(Slot.m_pRequest);
		Slot.m_Index = Pick;
	}
}

void CTeeDataBrowser::Render(CUIRect MainView)
{
	PollPreview();
	CUIRect TabBar, SearchRow, ListRect, BottomBar;
	CMenus *pMenus = &GameClient()->m_Menus;

	MainView.HSplitTop(20.0f, &TabBar, &MainView);
	MainView.HSplitTop(4.0f, nullptr, &MainView);
	const char *apCategories[] = {Localize("Skins"), Localize("Gameskins"), Localize("Entities")};
	static CButtonContainer s_aCategoryButtons[NUM_CATEGORIES];
	static CButtonContainer s_SortButton;
	const float TabWidth = TabBar.w / (float)NUM_CATEGORIES;
	for(int i = 0; i < NUM_CATEGORIES; i++)
	{
		CUIRect Button;
		TabBar.VSplitLeft(TabWidth, &Button, &TabBar);
		const int Corners = i == 0 ? IGraphics::CORNER_L : (i == NUM_CATEGORIES - 1 ? IGraphics::CORNER_R : IGraphics::CORNER_NONE);
		if(pMenus->DoButton_MenuTab(&s_aCategoryButtons[i], apCategories[i], m_Category == (ECategory)i, &Button, Corners, nullptr, nullptr, nullptr, nullptr, 4.0f))
		{
			if(m_Category != (ECategory)i)
			{
				ClearPreviews();
				m_Category = (ECategory)i;
				m_Page = 1;
				RequestPage();
			}
		}
	}

	MainView.HSplitTop(20.0f, &SearchRow, &MainView);
	MainView.HSplitTop(4.0f, nullptr, &MainView);
	CUIRect SearchBox, SortButton, RefreshButton;
	SearchRow.VSplitRight(70.0f, &SearchRow, &RefreshButton);
	SearchRow.VSplitRight(4.0f, &SearchRow, nullptr);
	SearchRow.VSplitRight(60.0f, &SearchBox, &SortButton);
	SearchRow.VSplitRight(4.0f, &SearchBox, nullptr);

	if(Ui()->DoEditBox_Search(&m_SearchInput, &SearchBox, 10.0f, !Ui()->IsPopupOpen() && !GameClient()->m_GameConsole.IsActive()))
	{
		m_Page = 1;
		RequestPage();
	}
	if(pMenus->DoButton_Menu(&s_SortButton, m_Sort == SORT_DATE ? Localize("Newest") : Localize("Name"), 0, &SortButton))
	{
		m_Sort = m_Sort == SORT_DATE ? SORT_NAME : SORT_DATE;
		m_Page = 1;
		RequestPage();
	}
	static CButtonContainer s_RefreshButton;
	if(pMenus->DoButton_Menu(&s_RefreshButton, Localize("Refresh"), 0, &RefreshButton))
		RequestPage();

	MainView.HSplitBottom(22.0f, &ListRect, &BottomBar);
	MainView = ListRect;

	if(m_vAssets.empty())
	{
		if(!m_Loading && m_aStatus[0] == '\0')
			RequestPage();
		Ui()->DoLabel(&MainView, m_Loading ? Localize("Loading...") : (m_aStatus[0] != '\0' ? m_aStatus : Localize("No results")), 12.0f, TEXTALIGN_MC);
	}
	else
	{
		static CListBox s_ListBox;
		static std::vector<CButtonContainer> s_vDownloadButtons;
		s_vDownloadButtons.resize(m_vAssets.size());
		if(s_vAssetVisible.size() != m_vAssets.size())
			s_vAssetVisible.resize(m_vAssets.size());
		std::fill(s_vAssetVisible.begin(), s_vAssetVisible.end(), false);

		// Keep regular tee skins compact, but give game-skins and entities
		// substantially taller rows so their image previews are easy to see.
		const float RowHeight = m_Category == CATEGORY_SKINS ? 56.0f : 96.0f;
		s_ListBox.DoStart(RowHeight, (int)m_vAssets.size(), 1, 3, -1, &MainView, false);
		for(int i = 0; i < (int)m_vAssets.size(); i++)
		{
			const CListboxItem Item = s_ListBox.DoNextItem(&m_vAssets[i], false);
			if(!Item.m_Visible)
				continue;
			s_vAssetVisible[i] = true;

			const SAsset &Asset = m_vAssets[i];
			CUIRect Row = Item.m_Rect;
			CUIRect Name, Button;
			Row.VSplitRight(80.0f, &Name, &Button);
			Name.VSplitRight(4.0f, &Name, nullptr);
			Button.VMargin(2.0f, &Button);
			Button.HMargin(8.0f, &Button);

			CUIRect Preview;
			// Give image-based categories a generous preview area. The wider
			// cap is useful for game-skin atlases, while the actual image is still
			// drawn with its original aspect ratio below.
			const float PreviewW = m_Category == CATEGORY_SKINS ? Name.h * 1.6f :
				std::clamp(Name.h * Asset.m_PreviewAspect, Name.h * 0.75f, Name.h * 4.0f);
			Name.VSplitLeft(PreviewW, &Preview, &Name);
			Name.VSplitLeft(8.0f, nullptr, &Name);
			Preview.Margin(3.0f, &Preview);
			if(m_Category == CATEGORY_SKINS && i < (int)s_vSkinParts.size() && s_vSkinParts[i].m_Body.IsValid())
			{
				const SSkinPartTextures &Parts = s_vSkinParts[i];
				CTeeRenderInfo TeeInfo;
				TeeInfo.m_OriginalRenderSkin.m_Body = Parts.m_Body;
				TeeInfo.m_OriginalRenderSkin.m_BodyOutline = Parts.m_BodyOutline;
				TeeInfo.m_OriginalRenderSkin.m_Feet = Parts.m_Feet;
				TeeInfo.m_OriginalRenderSkin.m_FeetOutline = Parts.m_FeetOutline;
				TeeInfo.m_OriginalRenderSkin.m_Hands = Parts.m_Hands;
				TeeInfo.m_OriginalRenderSkin.m_HandsOutline = Parts.m_HandsOutline;
				for(auto &Eye : TeeInfo.m_OriginalRenderSkin.m_aEyes)
					Eye = Parts.m_Eyes;
				TeeInfo.m_CustomColoredSkin = false;
				TeeInfo.m_ColorBody = ColorRGBA(1.0f, 1.0f, 1.0f, 1.0f);
				TeeInfo.m_ColorFeet = ColorRGBA(1.0f, 1.0f, 1.0f, 1.0f);
				TeeInfo.m_Size = std::min(Preview.w, Preview.h) * 1.12f;
				const vec2 TeePos(Preview.x + Preview.w * 0.5f, Preview.y + Preview.h * 0.54f);
				RenderTools()->RenderTee(CAnimState::GetIdle(), &TeeInfo, EMOTE_NORMAL, vec2(1.0f, 0.0f), TeePos);
			}
			else if(m_Category != CATEGORY_SKINS && Asset.m_PreviewTexture.IsValid())
			{
				// Keep the source image aspect ratio instead of stretching it.
				float ImageW = Preview.w;
				float ImageH = Preview.h;
				const float Aspect = std::max(0.01f, Asset.m_PreviewAspect);
				if(ImageW / ImageH > Aspect)
					ImageW = ImageH * Aspect;
				else
					ImageH = ImageW / Aspect;
				const float ImageX = Preview.x + (Preview.w - ImageW) * 0.5f;
				const float ImageY = Preview.y + (Preview.h - ImageH) * 0.5f;
				Graphics()->TextureSet(Asset.m_PreviewTexture);
				Graphics()->QuadsBegin();
				Graphics()->SetColor(1.0f, 1.0f, 1.0f, 1.0f);
				Graphics()->QuadsSetSubset(0.0f, 0.0f, 1.0f, 1.0f);
				IGraphics::CQuadItem QuadItem(ImageX, ImageY, ImageW, ImageH);
				Graphics()->QuadsDrawTL(&QuadItem, 1);
				Graphics()->QuadsEnd();
			}

			char aLabel[160];
			if(Asset.m_aAuthor[0] != '\0')
				str_format(aLabel, sizeof(aLabel), "%s  -  %s", Asset.m_aName, Asset.m_aAuthor);
			else
				str_copy(aLabel, Asset.m_aName);
			Ui()->DoLabel(&Name, aLabel, 9.0f, TEXTALIGN_ML);

			const bool ThisDownloading = m_pDownload && m_DownloadIndex == i;
			const char *pButtonLabel = Asset.m_Installed ? Localize("Installed") : (ThisDownloading ? Localize("Downloading") : Localize("Download"));
			if(pMenus->DoButton_Menu(&s_vDownloadButtons[i], pButtonLabel, Asset.m_Installed ? 1 : 0, &Button))
			{
				if(!Asset.m_Installed && !m_pDownload)
					StartDownload(i);
			}
		}
		s_ListBox.DoEnd();
	}

	CUIRect PrevButton, NextButton, PageLabel;
	BottomBar.HSplitTop(4.0f, nullptr, &BottomBar);
	BottomBar.VSplitLeft(60.0f, &PrevButton, &BottomBar);
	BottomBar.VSplitRight(60.0f, &BottomBar, &NextButton);
	PageLabel = BottomBar;

	const bool Searching = m_aLoadedQuery[0] != '\0';
	const int PageSize = Searching ? PAGE_SIZE_SEARCH : PAGE_SIZE_LISTING;
	const int NumPages = std::max(1, (int)std::ceil(m_TotalCount / (float)PageSize));

	static CButtonContainer s_PrevButton, s_NextButton;
	if(pMenus->DoButton_Menu(&s_PrevButton, Localize("Prev"), 0, &PrevButton) && m_Page > 1 && !m_Loading)
	{
		m_Page--;
		RequestPage();
	}

	char aPage[64];
	str_format(aPage, sizeof(aPage), Localize("Page %d of %d"), m_LoadedPage, NumPages);
	Ui()->DoLabel(&PageLabel, aPage, 9.0f, TEXTALIGN_MC);

	if(pMenus->DoButton_Menu(&s_NextButton, Localize("Next"), 0, &NextButton) && m_Page < NumPages && !m_Loading)
	{
		m_Page++;
		RequestPage();
	}
}
