#ifndef GAME_CLIENT_COMPONENTS_TEEDATA_BROWSER_H
#define GAME_CLIENT_COMPONENTS_TEEDATA_BROWSER_H

#include <engine/http.h>
#include <engine/graphics.h>

#include <game/client/component.h>
#include <game/client/lineinput.h>
#include <game/client/ui_rect.h>

#include <memory>
#include <vector>

// Browses and downloads community assets from https://teedata.net/.
//
// Catalog entries are read from the documented TeeData JSON API:
//   /api/skin/read, /api/gameskin/read, /api/entity/read
// with page, limit, sort and optional name query parameters.
// Asset files are served from https://teedata.net/databasev2<file_path>,
// where file_path is supplied by the API (for example, /skins/name/name.png).
class CTeeDataBrowser : public CComponent
{
public:
	enum ECategory
	{
		CATEGORY_SKINS = 0,
		CATEGORY_GAMESKINS,
		CATEGORY_ENTITIES,
		NUM_CATEGORIES,
	};

	enum ESort
	{
		SORT_DATE = 0,
		SORT_NAME,
		NUM_SORTS,
	};

	struct SAsset
	{
		char m_aName[96];
		char m_aAuthor[64];
		// Site-relative file path, e.g. "/skins/default/default.png".
		char m_aFilePath[256];
		bool m_Installed;
		IGraphics::CTextureHandle m_PreviewTexture;
		float m_PreviewAspect = 1.0f;
		bool m_PreviewRequested = false;
		bool m_PreviewFailed = false;
	};

	CTeeDataBrowser();

	int Sizeof() const override { return sizeof(*this); }
	void OnReset() override;
	void OnRender() override;
	void OnShutdown() override;

	void Render(CUIRect MainView);

private:
	void ClearPreviews();
	void PollPreview();

	std::shared_ptr<IHttpRequest> m_pPreviewRequest;
	int m_PreviewIndex = -1;
	bool m_PreviewFallbackFull = false;

	static constexpr int PAGE_SIZE_LISTING = 30;
	static constexpr int PAGE_SIZE_SEARCH = 12;
	static constexpr int MAX_ASSETS = 64;

	static const char *CategoryKey(ECategory Category);
	static const char *CategoryApiKey(ECategory Category);
	static const char *SortKey(ESort Sort);

	void BuildRequestUrl(char *pBuf, int BufSize) const;
	void RequestPage();
	void PollRequest();
	void ParseResponse(const unsigned char *pData, size_t Length);
	void ExtractAssets(const json_value *pCollection);

	// Returns the user-data path the asset is stored at, or false when the
	// name cannot be made into a safe filename.
	bool StoragePath(const SAsset &Asset, char *pBuf, int BufSize) const;
	void RefreshInstalled();
	void FinishDownload(bool Success);
	void ReloadAssetList(ECategory Category);
	void StartDownload(int Index);
	void PollDownload();
	void ValidateDownload();

	CLineInputBuffered<64> m_SearchInput;
	ECategory m_Category = CATEGORY_SKINS;
	ESort m_Sort = SORT_DATE;
	int m_Page = 1;
	int m_TotalCount = 0;

	// What the results currently on screen were fetched with, so the pager
	// stays correct while a new query is being typed or loaded.
	char m_aLoadedQuery[64] = "";
	int m_LoadedPage = 1;

	std::vector<SAsset> m_vAssets;
	char m_aStatus[128] = "";
	bool m_Loading = false;

	std::shared_ptr<IHttpRequest> m_pRequest;

	int m_DownloadIndex = -1;
	char m_aDownloadPath[IO_MAX_PATH_LENGTH] = "";
	std::shared_ptr<IHttpRequest> m_pDownload;
};

#endif
